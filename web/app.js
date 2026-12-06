const $ = id => document.getElementById(id);
const views = [['output','Console'],['tokens','Tokens'],['ast','AST'],['symbols','Symbols'],['tac','TAC'],['assembly','Assembly'],['machine','Machine code']];
const stages = [['tokens','Lexer'],['ast','Parser'],['symbols','Semantic'],['tac','IR'],['assembly','Assembly'],['machine','Machine'],['output','Execution']];
let examples = {}, current = 'output', result = null;
const source = $('source');
function editorInfo(){
  const n=source.value.split('\n').length;
  $('lines').textContent=Array.from({length:n},(_,i)=>i+1).join('\n');
  $('lines').scrollTop=source.scrollTop;
  $('editorinfo').textContent=`${n} lines · ${source.value.length} characters · MiniC`;
}
function status(text,bad=false){$('status').textContent=text;$('status').classList.toggle('bad',bad);}
function show(){
  let value='Compile a program to see its results here.';
  if(result){
    if(current==='output'){
      value=result.ok ? (result.output || '(No printed output)') : `${result.stage||'Compiler'} error\n${result.error}`;
      if(result.ok && result.return_value!==undefined) value+=`\n\nReturn value: ${result.return_value}`;
    }else value=result.phases?.[current]??'This phase has not completed.';
  }
  $('output').textContent=value;
  $('tabs').querySelectorAll('button').forEach(b=>{b.classList.toggle('active',b.dataset.key===current);b.setAttribute('aria-pressed',b.dataset.key===current);});
  $('pipeline').querySelectorAll('.phase').forEach(b=>{
    const failed = result?.failed_phase === b.dataset.key;
    const done = !!(b.dataset.key==='output' ? result?.ok&&result.return_value!==undefined : result?.phases?.[b.dataset.key]);
    b.classList.toggle('failed', failed);
    b.classList.toggle('done', done && !failed);
  });
}
for(const [key,name] of views){const b=document.createElement('button');b.textContent=name;b.dataset.key=key;b.onclick=()=>{current=key;show();};$('tabs').append(b);}
for(const [i,[key,name]] of stages.entries()){const b=document.createElement('div');b.className='phase';b.dataset.key=key;const n=document.createElement('b');n.textContent=String(i+1).padStart(2,'0');b.append(n,document.createTextNode(name));$('pipeline').append(b);}
function changed(){editorInfo();if(result){result=null;current='output';status('Source changed');$('resultinfo').textContent='Compile again to update results';show();}}
source.addEventListener('input',changed);source.addEventListener('scroll',()=>{$('lines').scrollTop=source.scrollTop;});
source.addEventListener('keydown',e=>{if(e.key==='Tab'){e.preventDefault();source.setRangeText('    ',source.selectionStart,source.selectionEnd,'end');changed();}if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();compile(true);}});
$('load').onclick=()=>{source.value=examples[$('example').value]||'';changed();};
$('reset').onclick=()=>{source.value='';changed();};
$('theme').onclick=()=>{const light=document.documentElement.classList.toggle('light');$('theme').textContent=light?'Dark mode':'Light mode';};
function save(text,name){const url=URL.createObjectURL(new Blob([text],{type:'text/plain'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);}
$('save').onclick=()=>save(source.value,'main.mc');
$('download').onclick=()=>save($('output').textContent,({ast:'ast.json',machine:'machine.json',assembly:'program.asm'})[current]||current+'.txt');
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('output').textContent);$('copy').textContent='Copied';setTimeout(()=>$('copy').textContent='Copy',1000);}catch{status('Copy unavailable',true);}};
let busy=false;
async function compile(execute){
  if(busy)return;busy=true;result=null;current='output';show();status('Compiling…');
  const start=performance.now();const submitted=source.value;
  for(const id of ['run','compile','load','reset'])$(id).disabled=true;source.readOnly=true;
  try{const response=await fetch('/api/compile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source:submitted,execute})});result=await response.json();status(result.ok?(execute?'Run complete':'Compiled'):(result.errors?.length?`${result.errors.length} syntax errors`:'Error'),!result.ok);}
  catch{result={ok:false,error:'Cannot reach the local server. Restart run.bat or run.sh.',phases:{}};status('Connection error',true);}
  finally{busy=false;source.readOnly=false;for(const id of ['run','compile','load','reset'])$(id).disabled=false;$('resultinfo').textContent=`${Math.round(performance.now()-start)} ms · ${Object.keys(result.phases||{}).length}/6 compilation outputs`;show();}
}
$('run').onclick=()=>compile(true);$('compile').onclick=()=>compile(false);
fetch('/api/examples').then(r=>r.json()).then(data=>{examples=data;if(!source.value){source.value=data.demo;changed();}}).catch(()=>status('Examples unavailable',true));
editorInfo();show();
