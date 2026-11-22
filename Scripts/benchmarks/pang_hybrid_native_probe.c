/* Controlled native-plan comparison; does not change the optimizer or dataset.
 * Loads only the two referenced adjacency matrices, retaining their real N.
 * Timed region follows PreparedRpqMatrix::execute: solve, duplicate, destroy.
 */
#define _POSIX_C_SOURCE 200809L
#include <LAGraphX.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static char probe_msg[LAGRAPH_MSG_LEN];
#define CHECK(call) do { GrB_Info info=(call); if(info!=GrB_SUCCESS) { \
    fprintf(stderr,"failure %d at %s:%d: %s\n",(int)info,__FILE__,__LINE__,probe_msg);exit(2); } } while(0)
static RPQMatrixPlan nodes[64];
static size_t used;
static RPQMatrixPlan *node(RPQMatrixOp op, RPQMatrixPlan *a, RPQMatrixPlan *b, GrB_Matrix mat) {
    for(size_t i=0;i<used;i++)
        if(nodes[i].op==op && nodes[i].lhs==a && nodes[i].rhs==b && nodes[i].mat==mat) return &nodes[i];
    if(used==64) {fprintf(stderr,"plan too large\n");exit(2);}
    nodes[used]=(RPQMatrixPlan){.op=op,.lhs=a,.rhs=b,.mat=mat,.res_mat=NULL};
    return &nodes[used++];
}
static RPQMatrixPlan *leaf(GrB_Matrix a) {return node(RPQ_MATRIX_OP_LABEL,NULL,NULL,a);}
static RPQMatrixPlan *star(RPQMatrixPlan *a) {return node(RPQ_MATRIX_OP_KLEENE,NULL,a,NULL);}
static RPQMatrixPlan *seq(RPQMatrixPlan *a,RPQMatrixPlan *b) {return node(RPQ_MATRIX_OP_CONCAT,a,b,NULL);}
static RPQMatrixPlan *alt(RPQMatrixPlan *a,RPQMatrixPlan *b) {return node(RPQ_MATRIX_OP_LOR,a,b,NULL);}
static RPQMatrixPlan *left(RPQMatrixPlan *a,RPQMatrixPlan *b) {return node(RPQ_MATRIX_OP_KLEENE_L,a,b,NULL);}
static RPQMatrixPlan *right(RPQMatrixPlan *a,RPQMatrixPlan *b) {return node(RPQ_MATRIX_OP_KLEENE_R,a,b,NULL);}
static RPQMatrixPlan *build(const char *name,GrB_Matrix ma,GrB_Matrix mb,GrB_Matrix md) {
    used=0;memset(nodes,0,sizeof(nodes));
    RPQMatrixPlan *a=leaf(ma),*b=leaf(mb),*d=leaf(md);
    if(strcmp(name,"q1_plain")==0) return seq(star(a),star(b));
    if(strcmp(name,"q1_l")==0) return left(a,star(b));
    if(strcmp(name,"q1_r")==0) return right(star(a),b);
    if(strcmp(name,"q4_current")==0) {
        RPQMatrixPlan *t=left(a,star(b));
        return left(a,left(b,left(t,d)));
    }
    if(strcmp(name,"q4_r_inner")==0) {
        RPQMatrixPlan *t=right(star(a),b);
        return left(a,left(b,left(t,d)));
    }
    if(strcmp(name,"q4_plain_inner")==0) {
        RPQMatrixPlan *t=seq(star(a),star(b));
        return left(a,left(b,left(t,d)));
    }
    if(strcmp(name,"q4_plain_outer")==0) {
        RPQMatrixPlan *t=left(a,star(b));
        return seq(seq(t,star(t)),d);
    }
    if(strcmp(name,"q4_rewrite_l")==0) return left(alt(a,b),d);
    if(strcmp(name,"q4_rewrite_plain")==0) return seq(star(alt(a,b)),d);
    fprintf(stderr,"unknown plan: %s\n",name);exit(2);
}
static GrB_Matrix load(const char *dir,int label,RPQMatrixStorage storage) {
    char path[4096];snprintf(path,sizeof(path),"%s/%d.txt",dir,label);
    FILE *f=fopen(path,"r");if(!f){perror(path);exit(2);}
    GrB_Matrix m=NULL;CHECK(LAGraph_MMRead(&m,f,probe_msg));fclose(f);
    CHECK(LAGraph_RPQMatrix_SetStorageOrientation(m,storage));
    CHECK(GrB_Matrix_wait(m,GrB_MATERIALIZE));return m;
}
static double elapsed(struct timespec a,struct timespec b) {
    return 1000.0*(b.tv_sec-a.tv_sec)+1e-6*(b.tv_nsec-a.tv_nsec);
}
int main(int argc,char **argv) {
    if(argc!=7) {fprintf(stderr,"usage: %s mm_dir case runs warmups target_zero_based expected_nnz\n",argv[0]);return 2;}
    const char *name=argv[2];int runs=atoi(argv[3]),warmups=atoi(argv[4]);
    GrB_Index target=strtoull(argv[5],NULL,10),expected=strtoull(argv[6],NULL,10);
    if(runs<=0||warmups<0)return 2;
    setvbuf(stdout,NULL,_IOLBF,0);
    CHECK(LAGraph_Init(probe_msg));
    RPQMatrixStorage storage=strncmp(name,"q1_",3)==0?RPQ_MATRIX_STORAGE_CSR:RPQ_MATRIX_STORAGE_CSC;
    CHECK(LAGraph_RPQMatrix_SetGlobalStorageOrientation(storage));
    GrB_Matrix a=load(argv[1],6,storage),b=load(argv[1],9,storage),d=NULL;
    GrB_Index n=0,nb=0;CHECK(GrB_Matrix_nrows(&n,a));CHECK(GrB_Matrix_nrows(&nb,b));
    if(n!=nb||target>=n)return 2;
    CHECK(LAGraph_RPQMatrix_label(&d,target,n,n));
    fprintf(stderr,"case=%s N=%"PRIu64" storage=%s\n",name,(uint64_t)n,storage==RPQ_MATRIX_STORAGE_CSR?"csr":"csc");
    for(int iteration=-warmups;iteration<runs;iteration++) {
        RPQMatrixPlan *root=build(name,a,b,d);
        GrB_Index nnz=0;GrB_Matrix result=NULL;struct timespec start,stop;
        clock_gettime(CLOCK_MONOTONIC,&start);
        CHECK(LAGraph_RPQMatrix(&nnz,root,probe_msg));
        CHECK(GrB_Matrix_dup(&result,root->res_mat));
        CHECK(LAGraph_DestroyRpqMatrixPlan(root));
        clock_gettime(CLOCK_MONOTONIC,&stop);
        if(nnz!=expected) {fprintf(stderr,"wrong result: got=%"PRIu64" expected=%"PRIu64"\n",(uint64_t)nnz,(uint64_t)expected);return 3;}
        printf("{\"case\":\"%s\",\"iteration\":%d,\"warmup\":%s,\"elapsed_ms\":%.9f,\"nnz\":%"PRIu64",\"n\":%"PRIu64",\"pairs\":",name,iteration,iteration<0?"true":"false",elapsed(start,stop),(uint64_t)nnz,(uint64_t)n);
        if(nnz<=32) {
            GrB_Index ii[32],jj[32],count=32;bool values[32];
            CHECK(GrB_Matrix_extractTuples_BOOL(ii,jj,values,&count,result));
            printf("[");for(GrB_Index k=0;k<count;k++)printf("%s[%"PRIu64",%"PRIu64"]",k?",":"",(uint64_t)ii[k],(uint64_t)jj[k]);printf("]");
        } else printf("null");
        printf("}\n");CHECK(GrB_Matrix_free(&result));
    }
    CHECK(GrB_Matrix_free(&a));CHECK(GrB_Matrix_free(&b));CHECK(GrB_Matrix_free(&d));
    CHECK(LAGraph_Finalize(probe_msg));return 0;
}
