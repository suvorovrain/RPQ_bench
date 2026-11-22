// Appended inside a copy of cost.rs, so diagnostics use the exact production formulas.
pub(super) fn probe_main() {
    use egg::{Extractor, RecExpr, Runner};
    use serde_json::{Value, json};
    use std::collections::HashMap;
    use std::io::{self, BufRead};
    use std::time::Instant;
    fn add(expr: &mut RecExpr<RpqPlan>,node:RpqPlan)->Id {
        if let Some(i)=expr.as_ref().iter().position(|n|*n==node){i.into()}else{expr.add(node)}
    }
    fn expression(v: &Value, expr: &mut RecExpr<RpqPlan>, labels: &HashMap<String, LabelMeta>) -> Id {
        if let Some(s)=v.as_str() {
            return add(expr,if let Some(m)=labels.get(s) {RpqPlan::Label(m.clone())}
                else {RpqPlan::NamedVertex(s.to_string())});
        }
        let a=v.as_array().unwrap();
        let op=a[0].as_str().unwrap();
        let x=expression(&a[1],expr,labels);
        let node=match op {
            "star"=>RpqPlan::Star([x]), "plus"=>RpqPlan::Plus([x]),
            _=>{
                let y=expression(&a[2],expr,labels);
                match op {"seq"=>RpqPlan::Seq([x,y]),"alt"=>RpqPlan::Alt([x,y]),
                    "lstar"=>RpqPlan::LStar([x,y]),"rstar"=>RpqPlan::RStar([x,y]),_=>panic!("bad op")}
            }
        };
        add(expr,node)
    }
    for line in io::stdin().lock().lines() {
        let line=line.unwrap(); if line.is_empty(){continue;}
        let spec:Value=serde_json::from_str(&line).unwrap();
        let n=spec["n"].as_f64().unwrap();
        let labels:HashMap<String,LabelMeta>=spec["labels"].as_object().unwrap().iter().map(|(k,v)|
            (k.clone(),LabelMeta{name:k.clone(),nvals:v["nnz"].as_u64().unwrap() as usize,
            nonzero_rows:v["rows"].as_u64().unwrap() as usize,
            nonzero_cols:v["cols"].as_u64().unwrap() as usize})).collect();
        let mut expr=RecExpr::default();expression(&spec["expr"],&mut expr,&labels);
        let mut model=PangHybridCostFn::new(n);
        let mut values:Vec<PangHybridEstimate>=Vec::new();
        let mut op_diagnostics=Vec::new();
        for node in expr.as_ref() {
            let out=model.cost(node,|id|values[usize::from(id)].clone());
            let own=match node {
                RpqPlan::Label(_)|RpqPlan::NamedVertex(_)=>out.estimate.score,
                RpqPlan::Star([a])|RpqPlan::Plus([a])=>out.estimate.score-values[usize::from(*a)].estimate.score,
                RpqPlan::Seq([a,b])|RpqPlan::Alt([a,b])|RpqPlan::LStar([a,b])|RpqPlan::RStar([a,b])=>
                    out.estimate.score-values[usize::from(*a)].estimate.score-values[usize::from(*b)].estimate.score,
            };
            op_diagnostics.push(json!({"node":format!("{node:?}"),"nnz":out.estimate.nnz,"core_nnz":out.core.nnz,
                "rows":out.estimate.rows,"cols":out.estimate.cols,"score":out.estimate.score,
                "own_score":own,"identity":out.has_identity}));
            values.push(out);
        }
        let estimate=values.last().unwrap();
        let tree_score=estimate.estimate.score;
        let dag_score:f64=op_diagnostics.iter().map(|x|x["own_score"].as_f64().unwrap()).sum();
        let mut result=json!({"key":spec["key"],"n":n,"nnz":estimate.estimate.nnz,
            "core_nnz":estimate.core.nnz,"rows":estimate.estimate.rows,"cols":estimate.estimate.cols,
            "score":tree_score,"dag_score":dag_score,"nodes":expr.len(),"trace":op_diagnostics});
        if let Some(a)=labels.get("a") {
            let a=model.label(a);
            result["steps_a"]=json!(model.closure_steps(&a,a.core.nnz));
            if let Some(b)=labels.get("b") {
                let b=model.label(b);
                result["ab_seq_nnz"]=json!(model.product(&a,&b,a.core.rows.max(b.core.cols).max(1.0)).0.core.nnz);
                result["ab_closure_nnz"]=json!(model.product(&a,&b,n.max(1.0)).0.core.nnz);
            }
        }
        if spec["optimize"].as_bool().unwrap_or(false) {
            // Production caches compiled rewrites in a LazyLock. Do not charge
            // rewrite parsing/compilation to each measured optimization.
            let rules=super::plan::make_rules();
            let mut elapsed=Vec::new();let mut best=None;
            for _ in 0..5 {
                let start=Instant::now();
                let runner=Runner::<RpqPlan,()>::default().with_explanations_disabled().with_expr(&expr)
                    .run(&rules);
                let (cost,selected)=Extractor::new(&runner.egraph,PangHybridCostFn::new(n)).find_best(runner.roots[0]);
                elapsed.push(start.elapsed().as_secs_f64()*1000.0);
                best=Some(json!({"score":cost.estimate.score,"expr":selected.to_string(),
                    "egraph_nodes":runner.egraph.total_size(),"stop":format!("{:?}",runner.stop_reason)}));
            }
            result["optimization"]=best.unwrap();result["prepare_ms"]=json!(elapsed);
        }
        println!("{}",result);
    }
}
