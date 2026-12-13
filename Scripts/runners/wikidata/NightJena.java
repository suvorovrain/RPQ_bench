import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import org.apache.jena.query.*;
import org.apache.jena.tdb2.TDB2Factory;
import org.apache.jena.system.Txn;
public class NightJena {
 public static void main(String[] args) throws Exception {
  long timeoutSeconds=Long.parseLong(args[2]);
  Dataset ds=TDB2Factory.connectDataset(args[0]);
  try {
   for(String line:Files.readAllLines(Path.of(args[1]))) {
    String[] cols=line.split("\t",2);
    System.out.println("BEGIN;"+cols[0]);
    try {
     for(int i=0;i<10;i++) {
      System.out.println("ITERATION;"+cols[0]+";"+i);
      System.out.flush();
      long start=System.nanoTime();
      Query q=QueryFactory.create(cols[1]); long parsed=System.nanoTime();
      int n=Txn.calculateRead(ds,()->{
       ArrayList<String> values=new ArrayList<>();
       try(QueryExecution ex=QueryExecution.dataset(ds).query(q).timeout(timeoutSeconds,TimeUnit.SECONDS).build()){
        ResultSet rs=ex.execSelect();
        while(rs.hasNext()){var row=rs.next(); values.add(row.getResource(q.getResultVars().get(0)).getURI());
          if(q.getResultVars().size()==2) values.add(row.getResource("t").getURI());}
       }
       return values.size()/q.getResultVars().size();
      });
      long end=System.nanoTime();
      System.out.println("TIMING;"+cols[0]+";"+i+";"+n+";"+(parsed-start)+";"+(end-parsed));
     }
    } catch (QueryCancelledException ex){System.out.println("TIMEOUT;"+cols[0]);}
      catch (RuntimeException ex){System.out.println("ERROR;"+cols[0]+";"+ex.toString().replace('\n',' '));}
   }
  } finally { ds.close(); }
 }
}
