const assert=require('node:assert/strict');let s={msg:'A',ratio:'1:1'},history=[],future=[];const clone=x=>JSON.parse(JSON.stringify(x)),render=()=>{};const els={};const $=k=>els[k]??={value:'',listeners:{},addEventListener(n,fn){this.listeners[n]=fn}};
const inputKeys=['msg','size','color','align','x','y','fit','bg1','bg2','brightness','blur','opacity','rotation','saturation','textOpacity','shadow','outline'];
const numericKeys=new Set(['size','x','y','brightness','blur','opacity','rotation','saturation','textOpacity','shadow','outline']);
let pendingEdit=null;
const sameState=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function pushHistory(previous){history.push(clone(previous));if(history.length>30)history.shift();future=[];}
function finishEdit(){if(!pendingEdit)return;const previous=pendingEdit.before;pendingEdit=null;if(!sameState(previous,s))pushHistory(previous);}
function remember(){finishEdit();pushHistory(s);}
function change(k,v){finishEdit();if(s[k]===v)return;pushHistory(s);s[k]=v;render();}
function readInput(k){return numericKeys.has(k)?Number($(k).value):$(k).value;}
for(const k of inputKeys){
 const el=$(k);
 el.addEventListener('input',()=>{if(pendingEdit?.key!==k){finishEdit();pendingEdit={key:k,before:clone(s)};}s[k]=readInput(k);render();});
 el.addEventListener('change',()=>{if(pendingEdit?.key===k){s[k]=readInput(k);finishEdit();render();}else change(k,readInput(k));});
 el.addEventListener('blur',()=>{if(pendingEdit?.key===k)finishEdit();});
}

function emit(k,n,v){const el=$(k);el.value=v;el.listeners[n]();}emit('msg','input','B');emit('msg','input','BC');emit('msg','change','BC');assert.equal(history.length,1);assert.equal(history[0].msg,'A');assert.equal(s.msg,'BC');emit('msg','input','BC');emit('msg','blur','BC');assert.equal(history.length,1);future.push({msg:'future'});emit('msg','input','Z');finishEdit();assert.equal(future.length,0);assert.equal(history[1].msg,'BC');change('ratio','1:1');assert.equal(history.length,2);console.log('4 isolated assertions groups PASS');