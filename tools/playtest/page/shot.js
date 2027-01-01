const {chromium,devices}=require('playwright');(async()=>{const [,,port,tok,out,scheme]=process.argv;const b=await chromium.launch();
const c=await b.newContext({viewport:{width:390,height:780},colorScheme:scheme||'light',hasTouch:true,isMobile:true});const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(String(e)));p.on('console',m=>{if(m.type()=='error')errs.push(m.text())});
await p.goto(`http://127.0.0.1:${port}/play?token=${tok}`);await p.waitForTimeout(1500);
for(const t of ['game','map','character','journal']){await p.click(`.tab-bar__btn[data-tab="${t}"]`);await p.waitForTimeout(200);await p.screenshot({path:`${out}-${t}.png`});}
const ov=await p.evaluate(()=>document.documentElement.scrollWidth);console.log('width',ov,'errors',errs);await b.close()})()
