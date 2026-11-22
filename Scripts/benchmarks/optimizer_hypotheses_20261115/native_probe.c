#define _POSIX_C_SOURCE 200809L
#include <LAGraphX.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static char message[LAGRAPH_MSG_LEN];
#define CHECK(call) do { GrB_Info z=(call); if(z!=GrB_SUCCESS) { \
 fprintf(stderr,"failure %d at line %d: %s\n",(int)z,__LINE__,message);exit(2);} } while(0)
#ifdef RPQ_ORIGINAL
uint64_t rpq_probe_calls[16], rpq_probe_hits;
#else
extern uint64_t rpq_probe_calls[16], rpq_probe_hits;
#endif
static RPQMatrixPlan nodes[128];
static size_t used;
static int sharing=1;
static RPQMatrixPlan *node(RPQMatrixOp op, RPQMatrixPlan *a, RPQMatrixPlan *b, GrB_Matrix m) {
    if(sharing) for(size_t i=0;i<used;i++)
        if(nodes[i].op==op&&nodes[i].lhs==a&&nodes[i].rhs==b&&nodes[i].mat==m) return nodes+i;
    if(used>=128) exit(3);
    nodes[used]=(RPQMatrixPlan){.op=op,.lhs=a,.rhs=b,.mat=m,.res_mat=NULL};
    return nodes+used++;
}
static RPQMatrixPlan *leaf(GrB_Matrix a){return node(RPQ_MATRIX_OP_LABEL,NULL,NULL,a);}
static RPQMatrixPlan *star(RPQMatrixPlan *a){return node(RPQ_MATRIX_OP_KLEENE,NULL,a,NULL);}
static RPQMatrixPlan *plus(RPQMatrixPlan *a){return node(RPQ_MATRIX_OP_KLEENE_PLUS,NULL,a,NULL);}
static RPQMatrixPlan *seq(RPQMatrixPlan *a,RPQMatrixPlan *b){return node(RPQ_MATRIX_OP_CONCAT,a,b,NULL);}
static RPQMatrixPlan *alt(RPQMatrixPlan *a,RPQMatrixPlan *b){return node(RPQ_MATRIX_OP_LOR,a,b,NULL);}
static RPQMatrixPlan *left(RPQMatrixPlan *a,RPQMatrixPlan *b){return node(RPQ_MATRIX_OP_KLEENE_L,a,b,NULL);}
static RPQMatrixPlan *right(RPQMatrixPlan *a,RPQMatrixPlan *b){return node(RPQ_MATRIX_OP_KLEENE_R,a,b,NULL);}
static RPQMatrixPlan *build(const char *name,GrB_Matrix ma,GrB_Matrix mb,GrB_Matrix md){
    used=0;memset(nodes,0,sizeof(nodes));
    RPQMatrixPlan *a=leaf(ma),*b=leaf(mb),*d=leaf(md);
    if(!strcmp(name,"q1_l"))return left(a,star(b));
    if(!strcmp(name,"q1_r"))return right(star(a),b);
    if(!strcmp(name,"q1_plain"))return seq(star(a),star(b));
    if(!strcmp(name,"q1_positive")){
        RPQMatrixPlan *pa=plus(a),*pb=plus(b);
        return alt(alt(pa,pb),seq(pa,pb));
    }
    if(!strcmp(name,"star_a"))return star(a);
    if(!strcmp(name,"plus_a"))return plus(a);
    if(!strcmp(name,"ab"))return seq(a,b);
    if(!strcmp(name,"union"))return alt(a,b);
    if(!strcmp(name,"bound_l"))return left(a,d);
    if(!strcmp(name,"bound_plain"))return seq(star(a),d);
    if(!strcmp(name,"q4_rewrite_l"))return left(alt(a,b),d);
    if(!strcmp(name,"q4_rewrite_plain"))return seq(star(alt(a,b)),d);
    if(!strcmp(name,"dag")){
        RPQMatrixPlan *t=getenv("RPQ_DAG_STAR")?star(a):plus(a);
        RPQMatrixPlan *u=sharing?t:(getenv("RPQ_DAG_STAR")?star(a):plus(a));
        return seq(t,u);
    }
    RPQMatrixPlan *t=NULL;
    if(!strcmp(name,"q4_l"))t=left(a,star(b));
    if(!strcmp(name,"q4_r"))t=right(star(a),b);
    if(!strcmp(name,"q4_plain"))t=seq(star(a),star(b));
    if(t)return left(a,left(b,left(t,d)));
    fprintf(stderr,"unknown case %s\n",name);exit(3);
}
static GrB_Matrix load(const char *file, RPQMatrixStorage storage){
    FILE *f=fopen(file,"r");if(!f){perror(file);exit(2);}
    GrB_Matrix m=NULL;CHECK(LAGraph_MMRead(&m,f,message));fclose(f);
    CHECK(LAGraph_RPQMatrix_SetStorageOrientation(m,storage));return m;
}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000.+t.tv_nsec/1e6;}
int main(int argc,char **argv){
    if(argc!=10){fprintf(stderr,"usage: probe A.mm B.mm case csr/csc threads runs warmups target expected_nnz\n");return 2;}
    int threads=atoi(argv[5]),runs=atoi(argv[6]),warmups=atoi(argv[7]);
    GrB_Index target=strtoull(argv[8],NULL,10),expected=strtoull(argv[9],NULL,10),n;
    RPQMatrixStorage storage=!strcmp(argv[4],"csr")?RPQ_MATRIX_STORAGE_CSR:RPQ_MATRIX_STORAGE_CSC;
    CHECK(LAGraph_Init(message));CHECK(LAGraph_SetNumThreads(1,threads,message));
    CHECK(LAGraph_RPQMatrix_SetGlobalStorageOrientation(storage));
    GrB_Matrix a=load(argv[1],storage),b=load(argv[2],storage),d=NULL;
    CHECK(GrB_Matrix_nrows(&n,a));CHECK(LAGraph_RPQMatrix_label(&d,target,n,n));
    int outer=0,inner=0;CHECK(LAGraph_GetNumThreads(&outer,&inner,message));
    fprintf(stderr,"CONFIG {\"threads_outer\":%d,\"threads_inner\":%d,\"n\":%llu,\"storage\":\"%s\"}\n",outer,inner,(unsigned long long)n,argv[4]);
    sharing=!getenv("RPQ_NO_SHARING");
    for(int iteration=-warmups;iteration<runs;iteration++){
        memset(rpq_probe_calls,0,sizeof(uint64_t)*16);rpq_probe_hits=0;
        RPQMatrixPlan *root=build(argv[3],a,b,d);GrB_Index count=0;GrB_Matrix result=NULL;
        double t0=now();CHECK(LAGraph_RPQMatrix(&count,root,message));
        if(!strcmp(argv[3],"q1_positive")){
            // A* B* = I union A+ union B+ union A+ B+. Materialize I once.
            GrB_Vector vector=NULL;GrB_Matrix identity=NULL;
            CHECK(GrB_Vector_new(&vector,GrB_BOOL,n));
            CHECK(GrB_Vector_assign_BOOL(vector,NULL,NULL,true,GrB_ALL,n,NULL));
            CHECK(GrB_Matrix_diag(&identity,vector,0));
            CHECK(GrB_eWiseAdd(root->res_mat,NULL,NULL,GrB_LOR,root->res_mat,identity,NULL));
            CHECK(GrB_Matrix_nvals(&count,root->res_mat));
            CHECK(GrB_Matrix_free(&identity));CHECK(GrB_Vector_free(&vector));
        }
        double t1=now();
        CHECK(GrB_Matrix_dup(&result,root->res_mat));CHECK(GrB_Matrix_wait(result,GrB_MATERIALIZE));double t2=now();
        CHECK(LAGraph_DestroyRpqMatrixPlan(root));double t3=now();
        if(count!=expected){fprintf(stderr,"wrong result got=%llu expected=%llu\n",(unsigned long long)count,(unsigned long long)expected);return 3;}
        printf("{\"iteration\":%d,\"warmup\":%s,\"solve_ms\":%.9f,\"copy_ms\":%.9f,\"destroy_ms\":%.9f,\"total_ms\":%.9f,\"nnz\":%llu,\"nodes\":%zu,\"cache_hits\":%llu,\"calls\":[",iteration,iteration<0?"true":"false",t1-t0,t2-t1,t3-t2,t3-t0,(unsigned long long)count,used,(unsigned long long)rpq_probe_hits);
        for(int i=0;i<16;i++)printf("%s%llu",i?",":"",(unsigned long long)rpq_probe_calls[i]);
        printf("],\"pairs\":");
        if(count<=4096){GrB_Index ii[4096],jj[4096],k=count;bool v[4096];CHECK(GrB_Matrix_extractTuples_BOOL(ii,jj,v,&k,result));printf("[");for(GrB_Index j=0;j<k;j++)printf("%s[%llu,%llu]",j?",":"",(unsigned long long)ii[j],(unsigned long long)jj[j]);printf("]");}
        else printf("null");
        printf("}\n");fflush(stdout);CHECK(GrB_Matrix_free(&result));
    }
    CHECK(GrB_Matrix_free(&a));CHECK(GrB_Matrix_free(&b));CHECK(GrB_Matrix_free(&d));CHECK(LAGraph_Finalize(message));return 0;
}
