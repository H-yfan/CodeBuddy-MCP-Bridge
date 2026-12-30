const path=require('path'),fs=require('fs'),crypto=require('crypto');
const base=process.env.WB_PROFILE_ROOT||__dirname;
const root=path.resolve(base,'../..');
const sessions=path.join(base,'.wb-sessions');
const valid=id=>typeof id==='string'&&/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(id);
function save(f,data){const t=f+'.'+crypto.randomUUID();fs.writeFileSync(t,data,{flag:'wx'});fs.renameSync(t,f)}
function folder(id){
 if(id===undefined)return base;
 if(!valid(id))throw Error('Invalid session');
 const dir=path.join(sessions,id.toLowerCase());
 if(!fs.existsSync(path.join(dir,'name.txt')))throw Error('Register this session first');
 return dir;
}
function init(id,label,source){
 const dir=path.join(sessions,id);fs.mkdirSync(dir,{recursive:true});
 for(const [k,v] of Object.entries({choice:{model:'auto'},lead:{enabled:false},review:{review:'off'}})){
  const f='.wb-'+k+'.json',dest=path.join(dir,f);
  if(!fs.existsSync(dest))save(dest,source&&fs.existsSync(path.join(source,f))?fs.readFileSync(path.join(source,f)):JSON.stringify(v));
 }
 if(!fs.existsSync(path.join(dir,'name.txt')))save(path.join(dir,'name.txt'),label);
 return dir;
}
function project(name){
 if(typeof name!=='string'||!name||name==='.'||name==='..'||/[\\/:]/.test(name)||!fs.statSync(path.join(root,name)).isDirectory())throw Error('Unknown project');
 const hex=crypto.createHash('sha256').update('project:'+name.toLowerCase()).digest('hex').slice(0,32);
 const id=hex.replace(/^(........)(....)(....)(....)(.*)$/,'$1-$2-$3-$4-$5');
 const d=init(id,'项目 · '+name,name==='AI'?base:null);
 if(!fs.existsSync(path.join(d,'project.txt')))save(path.join(d,'project.txt'),name);
 return id;
}
function info(id){
 const d=folder(id),get=k=>JSON.parse(fs.readFileSync(path.join(d,'.wb-'+k+'.json'),'utf8'));
 return {session:id,model:get('choice').model,enabled:get('lead').enabled,review:get('review').review};
}
function register(id,name,projectName){
 if(!valid(id))throw Error('CODEX_THREAD_ID missing');
 const pid=projectName?project(projectName):null;
 const dir=init(id,(name||id.slice(0,8)).slice(0,48),pid?folder(pid):base);
 if(pid){
  const f=path.join(dir,'parent.txt');
  if(fs.existsSync(f)&&fs.readFileSync(f,'utf8')!==pid)throw Error('Session belongs to another project');
  if(!fs.existsSync(f))save(f,pid);
 }
 const selected=pid&&!fs.existsSync(path.join(dir,'override'))?pid:id;
 save(path.join(sessions,'active.txt'),selected);
 return {...info(selected),thread:id,project:projectName};
}
function audit(id,model,state){
 try{fs.appendFileSync(path.join(base,'.wb-audit.jsonl'),JSON.stringify({time:new Date().toISOString(),scope:id,model,state})+'\n')}catch{}
}
module.exports={folder,register,project,info,audit};
if(require.main===module){
 if(process.argv[2]==='--init'){
  for(const f of fs.readdirSync(root,{withFileTypes:true}))if(f.isDirectory()&&!f.name.startsWith('.'))console.log(project(f.name));
 }else console.log(JSON.stringify(register(process.env.CODEX_THREAD_ID,process.argv[2],path.basename(process.cwd()))));
}
