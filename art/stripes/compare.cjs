// Node builds a local, self-contained measurement sheet. No network requests.
const fs = require('node:fs');
const path = require('node:path');
const root=path.resolve(__dirname,'../..');
const output=path.join(root,'build/ue');
const photo=process.argv[2] || path.join(root,'references/photos/portraits/1-Photo-1.jpg');
function uri(file,type){
  return 'data:image/'+type+';base64,'+fs.readFileSync(file).toString('base64');
}
fs.mkdirSync(output,{recursive:true});
const sharp=require('sharp');
const front={file:photo,type:'jpeg',w:589,h:1280,name:'Latest photo'};
const low={file:path.join(output,'landmarks.png'),type:'png',w:600,h:650,name:'Resting photo'};
const render=angle=>({file:path.join(root,'docs/portrait/angle'+angle+'.png'),type:'png',w:960,h:1080,name:'Blender'});
// Hand-picked centers of the eye openings. All labels are screen-relative.
const alert=[["Left eye",217,625,345,635],["Right eye",386,595,623,581],["Left ear",32,391,96,244],["Right ear",435,306,730,118],["Crown",266,418,430,294],["Left cheek",60,658,122,662],["Right cheek",530,602,880,572],["Freckle",313,676,500,728],["Nose tip",326,735,516,806],["Muzzle spot",265,744,436,826],["Mouth",330,757,530,838],["Chin",345,823,544,930]];
const matchPoints=[[369,633],[645,569],[90,252],[718,116],[424,294],[116,668],[876,550],[532,722],[550,798],[468,822],[556,830],[564,926]];
const match=alert.map(([label,x,y],i)=>[label,x,y,...matchPoints[i]]);
const relaxed=[["Left eye",278,328,345,548],["Right eye",440,326,615,548],["Left ear",72,52,182,186],["Right ear",520,54,778,186],["Crown",316,159,480,312],["Left cheek",117,350,108,630],["Right cheek",554,359,852,630],["Freckle",375,395,474,650],["Nose tip",378,457,480,730],["Muzzle spot",323,453,390,736],["Mouth",379,480,480,774],["Chin",373,553,480,898]];
// Second resting angle uses the same fixed landmarks on reference 38.
const bedPoints=[[455,590],[721,594],[238,156],[848,190],[510,292],[148,638],[886,674],[596,708],[600,784],[512,788],[588,818],[572,920]];
const bed=relaxed.map(([label,x,y],i)=>[label,x,y,...bedPoints[i]]);
const gamePoints=[[308,446],[532,446],[174,148],[666,148],[420,260],[120,528],[720,528],[416,530],[420,600],[346,604],[420,632],[420,732]];
const game=alert.map(([label,x,y],i)=>[label,x,y,...gamePoints[i]]);
const photos=alert.map(([label,x,y],i)=>[label,x,y,...relaxed[i].slice(1,3)]);
async function sheet(id,title,base,other,marks,note,box){
  for (const {file,w,h} of [base,other]) {
    const info = await sharp(file).metadata();
    if (info.width !== w || info.height !== h) throw Error('Recheck image dimensions and landmark coordinates for ' + file);
  }
  const src=uri(base.file,base.type);
  const render=uri(other.file,other.type);
  const [[,x,y,u,v],[,X,Y,U,V]]=marks;
  const dx=X-x,dy=Y-y,du=U-u,dv=V-v;
  // Eye alignment hides a spacing change. Measure against the cheeks first.
  const cheekSpan=col=>{
    const left=marks.find(row=>row[0]==='Left cheek');
    const right=marks.find(row=>row[0]==='Right cheek');
    return Math.hypot(right[col]-left[col],right[col+1]-left[col+1]);
  };
  const spacing=(dist,col)=>(100*dist/cheekSpan(col)).toFixed(1);
  const a=(dx*du+dy*dv)/(du*du+dv*dv),b=(dy*du-dx*dv)/(du*du+dv*dv);
  const c=x-a*u+b*v,d=y-b*u-a*v;
  const residuals=marks.map(([label,p,q,s,t])=>[label,p,q,a*s-b*t+c,b*s+a*t+d]);
  if (!residuals.slice(0,2).every(([,p,q,s,t])=>Math.hypot(p-s,q-t)<1e-6)) throw Error('Eye registration failed');
  function distance(x){return (Math.round(x)>0?'+':'')+Math.round(x)}
  const dots=residuals.map(([label,x,y,m,n],i)=>
    '<g><title>'+label+'</title><path d="M'+x+' '+y+' L'+m+' '+n+'" stroke="white" stroke-width="1.6"/>'+
    '<circle cx="'+x+'" cy="'+y+'" r="5.2" stroke="#18232b" stroke-width="1.2" fill="#5af4dd"/>'+
    '<path d="M'+m+' '+(n-6)+'l6 6 -6 6 -6 -6Z" stroke="#18232b" stroke-width="1.2" fill="#ffb25f"/>'+
    '</g>').join('');
  const overlay='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="'+box+'" width="589" height="700"><rect x="-200" y="-200" width="1200" height="1600" fill="#54616b"/><image xlink:href="'+src+'" width="'+base.w+'" height="'+base.h+'"/><g id="layer" opacity=".5"><rect x="-200" y="-200" width="1200" height="1600" fill="#54616b"/><image xlink:href="'+render+'" transform="matrix('+[a,b,-b,a,c,d].join(' ')+')" width="'+other.w+'" height="'+other.h+'"/></g><g id="markers">'+dots+'</g></svg>';
  const name=id==='Compare'?'Overlay':id;
  fs.writeFileSync(path.join(output,name+'.svg'),overlay);
  await sharp(Buffer.from(overlay)).png().toFile(path.join(output,name+'.png'));
  if(id==='Compare'){
    const panel=(opacity,show)=>sharp(Buffer.from(overlay.replace('opacity=".5"','opacity="'+opacity+'"').replace('id="markers"','id="markers" opacity="'+show+'"'))).resize(370).png().toBuffer();
    const labels='<svg xmlns="http://www.w3.org/2000/svg" width="1170" height="564">'+
      '<rect width="1170" height="564" fill="#132127"/><g font-family="Helvetica" font-size="21" fill="#faf8ef">'+
      '<text x="18" y="35">Stripes</text><text x="400" y="35">50% overlay</text><text x="782" y="35">Blender model</text>'+
      '<circle cx="27" cy="533" r="6" fill="#5af4dd"/><text x="43" y="540">Photo</text>'+
      '<path d="M149 525l8 8 -8 8 -8 -8Z" fill="#ffb25f"/><text x="166" y="540">Model</text>'+
      '<text x="400" y="540" font-size="18" fill="#bbcdcc">Aligned at the eye centers, with proportions preserved</text></g></svg>';
    const panels=await Promise.all([panel(0,0),panel(.5,1),panel(1,0)]);
    await sharp(Buffer.from(labels)).composite(panels.map((input,i)=>({input,top:53,left:18+382*i}))).png().toFile(path.join(output,'Comparison.png'));
  }
  const rows=residuals.slice(2).map(([label,x,y,m,n])=>'<tr><td>'+label+'</td><td>'+distance(m-x)+'</td><td>'+distance(n-y)+'</td></tr>').join('');
  const html=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
  <title>Stripes | ${title}</title>
  <style>
  *{box-sizing:border-box}body{background:#11191c;color:#f4f1ea;margin:0 auto;max-width:1160px;padding:26px;font:16px/1.4 system-ui}header,nav,label{display:flex;justify-content:space-between;align-items:center;gap:8px}header{margin-bottom:18px}h1{font:normal 36px Georgia;margin:0}small{color:#a5b8bc;letter-spacing:1.6px}main{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(300px,1fr);gap:32px}svg{width:100%;height:auto;display:block;border-radius:10px}section{position:sticky;top:12px;align-self:start}button{flex:1;border:1px solid #42575b;color:inherit;background:#1e2a2f;border-radius:8px;padding:10px;font:inherit;cursor:pointer}button:hover,button.on{background:#f2eee8;color:#131c20}input{accent-color:#5af4dd}input[type=range]{width:100%;margin:14px 0}label{justify-content:flex-start}b{font-weight:550}p{color:#bccacd;font-size:14px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}td,th{text-align:right;border-bottom:1px solid #354649;padding:7px 2px}td:first-child,th:first-child{text-align:left}th{color:#b3c4c7;font-weight:500}.key{display:flex;justify-content:space-between;font-size:14px;margin-top:16px}.key span:first-child{color:#5af4dd}.key span:last-child{color:#ffb25f}h2{font:normal 23px Georgia;margin-bottom:5px}@media(max-width:720px){body{padding:14px}main{display:block}section{position:static;margin-bottom:16px}h1{font-size:25px}small{font-size:10px}}</style>
  <header><h1>Stripes · ${title}</h1><small>LIKENESS STUDY</small></header>
  <nav style="margin-bottom:18px;justify-content:flex-start;flex-wrap:wrap">${[['Compare','Alert'],['Match','Alternate angle'],['Resting','Resting'],['Bed','Resting angle'],['Engine','Unreal'],['Photos','Photo vs photo']].map(([key,t])=>'<a style="margin-right:12px;color:'+(id===key?'#5af4dd':'#c9dddf')+'" href="'+key+'.html">'+t+'</a>').join('')}</nav><main><section>${overlay}<div class="key"><span>● &nbsp;${base.name}</span><b id="read">50%</b><span>◆ &nbsp;${other.name}</span></div><input id="mix" aria-label="Second layer opacity" type="range" min="0" max="100" value="50"><nav><button data-v="0">${base.name}</button><button class="on" data-v="50">Overlay</button><button data-v="100">${other.name}</button></nav></section>
  <aside><label><input type="checkbox" checked id="show"> Show landmark pairs</label><h2>What lines up?</h2>
  <p>${note}</p>
  <table><thead><tr><th>Landmark</th><th>Right (+)</th><th>Down (+)</th></tr></thead><tbody>${rows}</tbody></table>
  <p>Eye spacing as a share of cheek width is <b>${spacing(Math.hypot(dx,dy),1)}%</b> in the reference and <b>${spacing(Math.hypot(du,dv),3)}%</b> in the second layer. This estimate depends on head angle and where the fur ends.</p>
  <p>Offsets in reference pixels before browser scaling, diamond minus circle. Left and right refer to the screen. The centers of the eye openings are ${Math.hypot(dx,dy).toFixed(0)} pixels apart.</p>
  <h2>How to read this</h2><p>The first photo stays fixed. The second layer is rotated, uniformly scaled and shifted to match the two eye centers. Drag the slider to compare them. Both images retain their original proportions.</p><p>These marks are visual estimates. Head tilt, ear rotation, lens perspective and fur obscure the contours, particularly at the chin. Compare both angles before changing the sculpt.</p></aside></main>
  <script>const id=s=>document.getElementById(s);function set(v){id('mix').value=v;id('layer').setAttribute('opacity',v/100);id('read').textContent=v+'%';document.querySelectorAll('button').forEach(b=>b.classList.toggle('on',+b.dataset.v===+v))}id('mix').oninput=e=>set(e.target.value);id('show').onchange=e=>id('markers').style.display=e.target.checked?'':'none';document.querySelectorAll('button').forEach(b=>b.onclick=()=>set(b.dataset.v))</script></html>`;
  fs.writeFileSync(path.join(output,id+'.html'),html);
  console.table(residuals.map(([name,x,y,m,n])=>({name,right:distance(m-x),down:distance(n-y)})));
}
async function run(){
  const dir=path.join(root,'references/photos/batch-2');
  const source=path.join(dir,fs.readdirSync(dir).find(f=>f.startsWith('81924969372__')));
  await sharp(source).resize(1600).extract({left:220,top:0,width:600,height:650}).png().toFile(low.file);
  await sheet('Compare','Alert',front,render('alert'),alert,'The nose tip is close to the photo. Both ear tips sit to the right. Switch to Alternate angle to see how camera position changes the cheek and ear alignment.','0 205 589 700');
  await sheet('Match','Alternate angle',front,render('match'),match,'Same sculpt and expression, camera shifted 42 mm sideways. Compare both ears and the nose against the alert view.','0 205 589 700');
  await sheet('Resting','Resting',low,render(0),relaxed,'Compare the lip shadow and mouth corners. The chin marker estimates the shallow fold in the white fur. Camera pitch changes the nose height.','9 -31 589 700');
  await sheet('Bed','Resting angle',low,render('bed'),bed,'Same resting expression as the front view. This camera looks across the muzzle from the side. Check the nose, freckle, mouth and ears separately.','9 -31 589 700');
  const unreal={file:path.join(root,'docs/portrait/Unreal.png'),type:'png',w:840,h:900,name:'Unreal'};
  await sheet('Engine','Unreal',front,unreal,game,'This is the live engine capture with mesh fur. Compare the lid rims, fur at the cheek edges and the rounded base of the white bib. The Unreal portrait uses the resting expression.','-28 170 645 767');
  await sheet('Photos','Two photos',front,low,photos,'Stripes in both layers. The eye centers match by design. His ears and crown move substantially with posture and camera angle. The muzzle patch stays on the same side.','-65 177 682 810');
}
run().catch(e=>{console.error(e.message.slice(0,250));process.exitCode=1});
