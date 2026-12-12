import com.sun.source.tree.*;
import com.sun.source.util.*;
import java.net.URI;
import java.nio.file.*;
import java.util.*;
import javax.tools.*;

/** Parse and attribute an in-memory unit. No annotation processing, bytecode generation or user classpath. */
class Inspect extends TreeScanner<Void,Integer> {
    int depth, work, sort, aux, output;
    boolean recursive;
    String method = "";
    Map<String,Integer> growth = new HashMap<>(), declarations = new HashMap<>();
    Set<String> returned = new HashSet<>();

    @Override public Void visitMethod(MethodTree node,Integer d) {
        Inspect local = new Inspect();
        local.method = node.getName().toString();
        local.scan(node.getBody(),0);
        for (var item: local.growth.entrySet()) {
            if (local.returned.contains(item.getKey())) output=Math.max(output,item.getValue());
            else aux=Math.max(aux,item.getValue());
        }
        depth=Math.max(depth,local.depth);
        work=Math.max(work,local.work);
        sort=Math.max(sort,local.sort);
        aux=Math.max(aux,local.aux);
        output=Math.max(output,local.output);
        recursive |= local.recursive;
        return null;
    }

    @Override public Void scan(Tree n,Integer d) {
        if (n == null) return null;
        if (n instanceof ForLoopTree || n instanceof EnhancedForLoopTree ||
            n instanceof WhileLoopTree || n instanceof DoWhileLoopTree) {
            depth=Math.max(depth,++d);
        }
        if (n instanceof VariableTree var) declarations.put(var.getName().toString(),d);
        if (n instanceof ReturnTree ret && ret.getExpression() instanceof IdentifierTree id)
            returned.add(id.getName().toString());
        if (n instanceof MethodInvocationTree call) {
            String name=call.getMethodSelect().toString();
            if (name.equals(method) || name.equals("this."+method)) recursive=true;
            if (name.endsWith(".sort")) { sort=Math.max(sort,d+1); aux=Math.max(aux,1); }
            if (call.getMethodSelect() instanceof MemberSelectTree select) {
                String receiver=select.getExpression().toString();
                String attr=select.getIdentifier().toString();
                if (Set.of("add","put","append","push").contains(attr))
                    growth.merge(receiver,d-declarations.getOrDefault(receiver,0),Math::max);
                if (Set.of("contains","indexOf","forEach","reduce").contains(attr))
                    work=Math.max(work,d+1);
            }
        }
        return super.scan(n,d);
    }

    public static void main(String[] args) throws Exception {
        String code=Files.readString(Path.of("Input.java"));
        var unit=new SimpleJavaFileObject(URI.create("string:///Input.java"),JavaFileObject.Kind.SOURCE){
            @Override public CharSequence getCharContent(boolean ignored){ return code; }
            @Override public boolean isNameCompatible(String name,JavaFileObject.Kind kind){ return kind==JavaFileObject.Kind.SOURCE; }
        };
        var compiler=ToolProvider.getSystemJavaCompiler();
        var diagnostics=new DiagnosticCollector<JavaFileObject>();
        var flags=List.of("-proc:none","-implicit:none","-classpath","empty","-sourcepath","empty","--release","21","-Xmaxerrs","50");
        var task=(JavacTask)compiler.getTask(null,null,diagnostics,flags,null,List.of(unit));
        Inspect costs=new Inspect();
        for (var tree:task.parse()) costs.scan(tree,0);
        int syntax=diagnostics.getDiagnostics().size();
        task.analyze();
        var rows=new StringJoiner(",","[","]");
        int i=0;
        for(var issue: diagnostics.getDiagnostics()){
            boolean parse=i++<syntax;
            if(issue.getKind()!=Diagnostic.Kind.ERROR)continue;
            String key=issue.getCode();
            if(!key.matches("[a-z0-9.]+"))continue;
            rows.add("["+issue.getLineNumber()+","+issue.getColumnNumber()+",\""+key+"\","+parse+"]");
        }
        System.out.printf("[%s,[%d,%d,%d,%d,%d,%b]]%n",rows,costs.depth,costs.work,costs.sort,costs.aux,costs.output,costs.recursive);
    }
}
