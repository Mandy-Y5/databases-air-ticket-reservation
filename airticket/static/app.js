/* Charts use local canvas: the adjacent table remains the accessible source of truth. */
for (const el of document.querySelectorAll('[data-back]')) el.addEventListener('click',()=>history.back());
for (const el of document.querySelectorAll('input[name="price"]')) el.setAttribute('step','0.01');
function chart(canvas){
  const rows=JSON.parse(canvas.dataset.values); const values=rows.map(r=>Number(r.value));
  const width=canvas.clientWidth||450, height=235, ratio=window.devicePixelRatio||1;
  canvas.width=width*ratio;canvas.height=height*ratio;
  const ctx=canvas.getContext('2d');ctx.scale(ratio,ratio);ctx.font='11px -apple-system, sans-serif';
  const colors=['#d64d2a','#647f69','#183e50','#baa679','#8da3aa'];
  if(canvas.dataset.kind==='pie'){
    const total=values.reduce((a,b)=>a+b,0);if(!total)return;
    let angle=-Math.PI/2;const cx=Math.min(width*.32,145),cy=110,r=78;
    values.forEach((v,i)=>{const next=angle+v/total*Math.PI*2;ctx.beginPath();ctx.moveTo(cx,cy);ctx.arc(cx,cy,r,angle,next);ctx.fillStyle=colors[i%colors.length];ctx.fill();angle=next;});
    ctx.beginPath();ctx.arc(cx,cy,43,0,Math.PI*2);ctx.fillStyle='#fff';ctx.fill();
    rows.forEach((r,i)=>{const x=width*.62,y=85+i*32;ctx.fillStyle=colors[i%colors.length];ctx.fillRect(x,y-10,9,9);ctx.fillStyle='#162b38';ctx.fillText(`${r.name} ${Math.round(values[i]/total*100)}%`,x+15,y);});
  } else {
    const max=Math.max(1,...values),left=52,right=14,base=192,top=25,step=(width-left-right)/rows.length;
    ctx.strokeStyle='#dce1dc';ctx.beginPath();ctx.moveTo(left,top);ctx.lineTo(left,base);ctx.lineTo(width-right,base);ctx.stroke();
    ctx.fillStyle='#687981';ctx.textAlign='right';ctx.fillText(max.toLocaleString(undefined,{maximumFractionDigits:0}),left-7,top+4);ctx.fillText('0',left-7,base+3);
    rows.forEach((r,i)=>{const bar=Math.min(38,step*.65),h=values[i]/max*(base-top),x=left+i*step+step/2;ctx.fillStyle=colors[i%colors.length];ctx.fillRect(x-bar/2,base-h,bar,h);ctx.textAlign='center';ctx.fillStyle='#687981';let label=String(r.name||r.email||'');if(/^\d{4}-\d{2}$/.test(label))label=label.slice(2);const limit=Math.max(5,Math.floor(step/6));if(label.length>limit)label=label.slice(0,limit-1)+'…';ctx.fillText(label,x,base+22);ctx.fillStyle='#162b38';ctx.fillText(values[i].toLocaleString(undefined,{maximumFractionDigits:2}),x,Math.max(14,base-h-6));});
  }
}
function redraw(){for(const c of document.querySelectorAll('canvas.chart'))chart(c);}
redraw();window.addEventListener('resize',redraw);
