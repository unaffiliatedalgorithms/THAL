// Run the actual offline script with a minimal DOM and mocked clipboard.
const fs=require('node:fs'), assert=require('node:assert/strict');
const crypto=require('node:crypto').webcrypto;
const page=fs.readFileSync('docs/index.html','utf8');
const original=fs.readFileSync('docs/THAL-770.txt','utf8');
const nodes={prompt:{value:original,focus(){},select(){},setSelectionRange(a,b){this.selected=this.value.slice(a,b)}}};
const document={
 getElementById:id=>nodes[id]??={appendChild(){}},
 createElementNS:()=>({setAttribute(){}})
};
const navigator={clipboard:{writeText:async s=>nodes.copied=s}};
const run=new Function('document','navigator','crypto','location','fetch',page.split('<script>')[1].split('</script>')[0].replace('\ninit();','\nreturn init();'));
async function check(){
 const link=page.match(/id="source" href="([^"]+)"/)[1];
 assert.equal(link,'./THAL-770.txt');
 const changed=original.replace('Set up an expectation','Test a new expectation');
 const legacy=changed.split('The footer has three')[0]+'The footer contains two independently shuffled sequences.\n'+
  changed.slice(changed.indexOf('1. Open with'),changed.indexOf('5. End with'))+'5. Close\nPAIRS\n| 1A 2B';
 for(const [protocol,source,expected] of [
  ['https:',changed,changed],['https:',legacy,changed],['https:','broken',original],['https:',null,original],['file:',null,original]
 ]){
  nodes.source={href:link};
  nodes.prompt.value=original;
  let called=false;
  await run(document,navigator,crypto,{protocol},async url=>{
   called=true;
   if(!source) throw Error('Offline');
   return new Response(source);
  });
  assert.equal(called,protocol==='https:');
  await nodes.copy.onclick();
  assert.equal(nodes.copied.split('\n| ')[0],expected.split('\n| ')[0]);
 }
 for(let trial=0;trial<100;trial++){
  const text=nodes.prompt.value;
  assert.equal(text.split('\n| ')[0],original.split('\n| ')[0]);
  const rows=text.split('\n| ').slice(1).map(s=>s.split('\n')[0].split(' '));
  assert.deepEqual(rows.map(r=>r.length),[7,11,10]);
  const alphabets=['1234567','ABCDEFGHJKL','♪☘☺∀#«±★§!'];
  rows.forEach((r,i)=>assert.deepEqual([...r].sort(),[...alphabets[i]].sort()));
  const codes=[];
  const pos=[0,0,0];
  for(let turn=0;turn<=770;turn++){
   const code=rows.map((r,i)=>r[pos[i]]).join('');
   rows.forEach((r,i)=>pos[i]=(pos[i]+1)%r.length);
   assert.deepEqual(rows.map((r,i)=>(r.indexOf(code[i])+1)%r.length),pos);
   codes.push(code);
  }
  assert.equal(new Set(codes.slice(0,770)).size,770);
  assert.equal(codes[770],codes[0]);
  assert.equal(nodes.code.textContent,codes[0]);
  assert(nodes.tension.textContent.includes('⇄'));
  assert(!nodes.genre.textContent.includes('undefined'));
  assert.equal(await (await fetch(nodes.save.href)).text(),text);
  await nodes.copy.onclick();
  assert.equal(nodes.copied,text);
  nodes.shuffle.onclick();
 }
 navigator.clipboard=null;
 await nodes.copy.onclick();
 assert(nodes.panel.open);
 assert.equal(nodes.prompt.selected,nodes.prompt.value);
 console.log('100 decks passed, including preview, copy, download and manual fallback.');
}
check().catch(e=>{console.error(e);process.exitCode=1});
