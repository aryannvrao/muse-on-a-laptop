import json,re,os,subprocess
P=os.getcwd().replace('\\','/').rsplit('/',1)[0]; S="SCRATCH"; w=lambda p:p.replace('/','\\')
cc={x["output"].replace('\\','/'):x for x in json.load(open(P+"/b24/nin/compile_commands.json"))}
x=cc["src/CMakeFiles/llama.dir/llama-kv-cache.cpp.obj"]; c=x["command"]; G=S+"/src/llama.cpp-b13614"; N=P+"/b24/src"
c=c.replace(w(G),w(N)).replace(G,N); src=w(N+"/src/llama-kv-cache.cpp"); mine=w(P+"/hear/src/llama-kv-cache.cpp"); assert src in c
c=c.replace(src,mine); obj=w(P+"/hear/obj/llama-kv-cache.cpp.obj"); c=re.sub(r"/Fo\S+",lambda m:"/Fo"+obj,c); c=re.sub(r"/Fd\S+",lambda m:"/Fd"+w(P+"/hear/obj/"),c)
t=open(P+"/b24/build/build.ninja",encoding="utf-8").read(); i=t.index("build bin\\llama.dll"); b=t[i:].split("\nbuild ")[0]
content=re.search(r"\n  content = (.*)",b).group(1).replace("$:",":").replace("$ "," "); cmd=re.search(r"\n  cmd = (.*)",b).group(1)
old=[o for o in content.split() if o.endswith("llama-kv-cache.cpp.obj")]; assert len(old)==1; content=content.replace(old[0],obj)
open("obj/llama.rsp","w").write(content); cmd=cmd.replace("@bin\\llama.dll.rsp","@"+w(P+"/hear/obj/llama.rsp")).replace("/out:bin\\llama.dll","/out:"+w(P+"/hear/obj/llama.dll")).replace("/implib:src\\llama.lib","/implib:"+w(P+"/hear/obj/llama.lib")).replace("/pdb:bin\\llama.pdb","/pdb:"+w(P+"/hear/obj/llama.pdb"))
open("mk.bat","w").write('@echo off\r\nset "NoDefaultCurrentDirectoryInExePath="\r\ncall "C:\\Program Files (x86)\\Intel\\oneAPI\\setvars.bat" intel64 --force >nul 2>&1\r\ncd /d "'+w(P+"/b24/build")+'"\r\n'+c+'\r\nif errorlevel 1 exit /b 1\r\n'+cmd+'\r\n')
print(c[-300:]); print(cmd[-400:])
