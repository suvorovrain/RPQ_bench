#!/usr/bin/env python3
"""Prepare an isolated, instrumented copy of the current native RPQ executor."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LAGRAPH = REPO / 'Databases/pathrex/pathrex-sys/deps/LAGraph'


def instrument(source):
    source = '#define _POSIX_C_SOURCE 200809L\n' + source
    helpers = r'''
#include <stdlib.h>
#include <stdint.h>
uint64_t rpq_probe_calls[16], rpq_probe_hits;
static double rpq_now(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000.0 + t.tv_nsec / 1000000.0;
}
static void rpq_event(RPQMatrixPlan *p, const char *op, double begin,
                     double init, double loop, double append, unsigned iterations) {
    if (!getenv("RPQ_PROFILE")) return;
    GrB_Index nnz=0; GrB_Matrix_nvals(&nnz,p->res_mat);
    fprintf(stderr,"PROFILE {\"node\":\"%p\",\"op\":\"%s\",\"init_ms\":%.9f,"
        "\"loop_ms\":%.9f,\"append_ms\":%.9f,\"exclusive_ms\":%.9f,"
        "\"iterations\":%u,\"nnz\":%llu}\n",(void*)p,op,init-begin,
        loop-init,append-loop,rpq_now()-begin,iterations,(unsigned long long)nnz);
}
static GrB_Info rpq_expand(GrB_Matrix s, GrB_Matrix a, GrB_Matrix b, bool structural) {
    if (getenv("RPQ_UNMASKED"))
        return GrB_mxm(s,NULL,GrB_LOR,sr,a,b,NULL);
    return GrB_mxm(s,s,NULL,sr,a,b,structural ? GrB_DESC_SC : GrB_DESC_C);
}
'''
    pos = 'static GrB_Monoid op = GrB_NULL ;'
    source = source.replace(pos, pos + '\n' + helpers)
    source = source.replace('if (plan->res_mat != NULL)\n    {\n        return (GrB_SUCCESS)',
                            'if (plan->res_mat != NULL)\n    {\n        rpq_probe_hits++;\n        return (GrB_SUCCESS)')
    source = source.replace('    switch (plan->op)\n    {',
                            '    rpq_probe_calls[plan->op]++;\n    switch (plan->op)\n    {')
    names = ['LAGraph_RPQMatrixKleene', 'LAGraph_RPQMatrixKleene_L', 'LAGraph_RPQMatrixKleene_R']
    for i, name in enumerate(names):
        start = source.index('static GrB_Info ' + name + '(')
        end = source.index('\n}\n', start) + 3
        body = source[start:end]
        if i == 0:
            body = body.replace('    if (reflexive)\n',
                                '    double begin=rpq_now(); unsigned iterations=0;\n'
                                '    bool late = reflexive && getenv("RPQ_LATE_IDENTITY");\n'
                                '    if (reflexive && !late)\n', 1)
            body = body.replace('    GrB_Index previous ;', '    double init=rpq_now();\n    GrB_Index previous ;')
            body = body.replace('GRB_TRY(GrB_mxm(S, S, GrB_NULL, sr, S, B, GrB_DESC_SC)) ;',
                                'GRB_TRY(rpq_expand(S,S,B,true)); iterations++;')
            addition = '''    double loop=rpq_now();
    if (late) {
        GrB_Index n; GRB_TRY(GrB_Matrix_nrows(&n,B));
        GrB_Vector diag; GrB_Matrix identity;
        GRB_TRY(GrB_Vector_new(&diag,GrB_BOOL,n));
        GRB_TRY(GrB_Vector_assign_BOOL(diag,NULL,NULL,true,GrB_ALL,n,NULL));
        GRB_TRY(GrB_Matrix_diag(&identity,diag,0));
        GRB_TRY(GrB_eWiseAdd(S,NULL,NULL,GrB_LOR,S,identity,NULL));
        GRB_TRY(GrB_Matrix_wait(S,GrB_MATERIALIZE));
        GRB_TRY(GrB_Matrix_free(&identity)); GRB_TRY(GrB_Vector_free(&diag));
    }
    double append=rpq_now();
'''
            body = body.replace('    plan->res_mat = S ;', addition + '    plan->res_mat = S ;\n'
                                '    rpq_event(plan,reflexive ? "star":"plus",begin,init,loop,append,iterations);')
        else:
            body = body.replace('    // S <-', '    double begin=rpq_now(); unsigned iterations=0;\n    // S <-',1)
            body = body.replace('    bool changed = true ;','    double init=rpq_now();\n    bool changed = true ;')
            call = 'A, S' if i == 1 else 'S, B'
            body = body.replace(f'GRB_TRY(GrB_mxm(S, S, NULL, sr, {call}, GrB_DESC_C)) ;',
                                f'GRB_TRY(rpq_expand(S,{call},false)); iterations++;')
            body = body.replace('    plan->res_mat = S ;', '    double loop=rpq_now();\n    plan->res_mat = S ;\n'
                                f'    rpq_event(plan,"{"lstar" if i == 1 else "rstar"}",begin,init,loop,loop,iterations);')
        source = source[:start] + body + source[end:]
    return source


def main():
    output = HERE / 'prepared'
    output.mkdir(exist_ok=True)
    src = LAGRAPH / 'experimental/algorithm/LAGraph_RPQMatrix.c'
    raw = src.read_text()
    (output/'instrumented.c').write_text(instrument(raw))
    (output/'original.c').write_text(raw)
    # The existing installed native headers already contain the Plus operation.
    for name in ['cost.rs','plan.rs']:
        shutil.copyfile(REPO/'Databases/pathrex/pathrex/src/rpq/rpqmatrix'/name,output/name)
    (output/'provenance.json').write_text(json.dumps({
        'native_source':str(src.relative_to(REPO)),
        'native_sha256':hashlib.sha256(raw.encode()).hexdigest(),
        'cost_sha256':hashlib.sha256((output/'cost.rs').read_bytes()).hexdigest(),
        'plan_sha256':hashlib.sha256((output/'plan.rs').read_bytes()).hexdigest(),
        'pathrex_commit':subprocess.check_output(['git','-C',str(REPO/'Databases/pathrex'),'rev-parse','HEAD'],text=True).strip(),
        'lagraph_commit':subprocess.check_output(['git','-C',str(LAGRAPH),'rev-parse','HEAD'],text=True).strip(),
        'analysis_excluded':True},indent=2)+'\n')


if __name__ == '__main__': main()
