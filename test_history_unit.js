// Supplemental unit tests against the actual embedded application source (not a copied model).
// Run: node test_history_unit.js
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict'), path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const script=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
const start=script.indexOf('const inputKeys=');const end=script.indexOf('for(const r of Object.keys(ratios))',start);
assert(start>=0&&end>start);
const handlers=script.slice(script.indexOf("$('undo').onclick="),script.indexOf('bindGesture(c,e=>move(e));'));
const setup=`let s={msg:'A',x:50,y:50,bg:'desert',image:null},history=[],future=[];const clone=x=>JSON.parse(JSON.stringify(x)),render=()=>{},sync=()=>{};const els={};const $=k=>els[k]??={value:'',listeners:{},addEventListener(n,fn){this.listeners[n]=fn}};async function apply(next){s=clone(next)};`;
const checks=[
 ['input_coalescing',`emit('msg','input','B');emit('msg','input','BC');emit('msg','change','BC');assert.equal(history.length,1);assert.equal(history[0].msg,'A');assert.equal(s.msg,'BC');`],
 ['no_op_input_preserves_redo',`future=[{msg:'B'}];emit('msg','input','A');emit('msg','blur','A');assert.equal(history.length,0);assert.equal(future.length,1);`],
 ['no_op_sync_preserves_redo',`future=[{msg:'B'}];mutateSync(()=>{s.x=s.y=50});assert.equal(history.length,0);assert.equal(future.length,1);`],
 ['real_sync_clears_redo',`future=[{msg:'B'}];mutateSync(()=>{s.x=30});assert.equal(history.length,1);assert.equal(history[0].x,50);assert.equal(future.length,0);`],
 ['no_op_gesture',`future=[{msg:'B'}];startGesture(el,event,()=>{});endGesture(el,event);assert.equal(history.length,0);assert.equal(future.length,1);`],
 ['drag_coalesced',`startGesture(el,event,()=>{s.x=20});moveGesture(el,event,()=>{s.x=30});moveGesture(el,event,()=>{s.x=40});assert.equal(history.length,0);endGesture(el,event);assert.equal(history.length,1);assert.equal(history[0].x,50);assert.equal(s.x,40);endGesture(el,event);assert.equal(history.length,1);`],
 ['drag_returns_to_original',`future=[{msg:'B'}];startGesture(el,event,()=>{s.x=20});moveGesture(el,event,()=>{s.x=50});endGesture(el,event);assert.equal(history.length,0);assert.equal(future.length,1);`],
 ['foreign_pointer_and_cancel',`startGesture(el,event,()=>{s.x=20});moveGesture(el,{pointerId:2},()=>{s.x=90});endGesture(el,{pointerId:2});assert.equal(s.x,20);assert.equal(history.length,0);endGesture(el,event);assert.equal(history.length,1);`],
 ['undo_redo_branch',`edit('B');edit('C');await $('undo').onclick();assert.equal(s.msg,'B');await $('undo').onclick();assert.equal(s.msg,'A');await $('redo').onclick();assert.equal(s.msg,'B');await $('redo').onclick();assert.equal(s.msg,'C');await $('undo').onclick();edit('D');assert.equal(future.length,0);await $('redo').onclick();assert.equal(s.msg,'D');`],
 ['undo_finalizes_gesture',`startGesture(el,event,()=>{s.x=20});await $('undo').onclick();assert.equal(s.x,50);assert.equal(pendingGesture,null);moveGesture(el,event,()=>{s.x=90});assert.equal(s.x,50);endGesture(el,event);assert.equal(history.length,0);`],
 ['history_limit',`for(let i=0;i<35;i++)edit(String(i));assert.equal(history.length,30);`],
 ['no_op_background_state',`future=[{msg:'B'}];mutateSync(()=>{s.bg='desert';s.image=null});assert.equal(history.length,0);assert.equal(future.length,1);`]
];
const helpers=`const event={pointerId:1,button:0},el={setPointerCapture(){},hasPointerCapture(){return true}};function emit(k,n,v){$(k).value=v;$(k).listeners[n]()}function edit(v){emit('msg','input',v);emit('msg','change',v);}`;
(async()=>{const result=[];for(const [id,code] of checks){try{await vm.runInNewContext(`(async()=>{${setup}\n${script.slice(start,end)}\n${handlers}\n${helpers}\n${code}})()`,{assert});result.push({id,result:'PASS'});}catch(e){result.push({id,result:'FAIL',detail:String(e)});}}const report={scope:'actual source history/gesture logic; mocked DOM and image apply; not fixed browser tests',pass_count:result.filter(r=>r.result==='PASS').length,test_count:result.length,results:result};console.log(JSON.stringify(report,null,2));if(report.pass_count!==report.test_count)process.exitCode=1;})();
