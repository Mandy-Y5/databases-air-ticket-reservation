/* Report tables are available while Chart.js loads. */
function renderCharts(){
  if(typeof Chart==='undefined'){
    for(const canvas of document.querySelectorAll('[data-chart]')){
      const message=document.createElement('p');message.className='chart-unavailable';message.textContent='Chart preview is unavailable. All report values are listed in the table below.';canvas.replaceWith(message);
    }
    return;
  }
  Chart.defaults.font.family='"DM Sans", system-ui, sans-serif';
  Chart.defaults.color='#4A5565';
  Chart.defaults.plugins.legend.labels.usePointStyle=true;
  for(const canvas of document.querySelectorAll('[data-chart]')){
    const rows=JSON.parse(canvas.dataset.rows);const pie=canvas.dataset.chart==='doughnut';
    const values=rows.map(r=>Number(r.value));const labels=rows.map(r=>String(r.name));
    const compact=s=>/^\d{4}-\d{2}$/.test(s)?new Date(s+'-02').toLocaleDateString('en-US',{month:'short',year:'2-digit'}):s.length>19?s.slice(0,17)+'…':s;
    new Chart(canvas,{type:pie?'doughnut':'bar',data:{labels,datasets:[{label:canvas.getAttribute('aria-label'),data:values,
      backgroundColor:pie?['#326d74','#c8773c']:values.map((_,i)=>i===values.length-1?'#c8773c':'#326d74'),
      borderRadius:pie?0:5,borderWidth:pie?4:0,borderColor:'#fff',maxBarThickness:42,hoverBackgroundColor:pie?['#205461','#aa592b']:undefined}]},
      options:{responsive:true,maintainAspectRatio:false,cutout:pie?'68%':undefined,animation:{duration:350},
        plugins:{legend:{display:pie,position:'bottom',labels:{padding:15,font:{size:12}}},tooltip:{callbacks:{label:c=>`${c.dataset.label||''}: ${Number(c.raw).toLocaleString('en-US',{maximumFractionDigits:2})}`}}},
        scales:pie?{}:{x:{grid:{display:false},border:{display:false},ticks:{font:{family:'DM Sans',size:12},autoSkip:true,autoSkipPadding:18,maxRotation:0,callback:function(v){return compact(this.getLabelForValue(v));}}},y:{beginAtZero:true,border:{display:false},grid:{color:'#EDF0F4'},ticks:{precision:0,padding:10,font:{family:'DM Sans',size:12}}}}}});
  }
}
if (typeof Chart !== 'undefined' || !document.querySelector('[data-chart]')) {
  renderCharts();
} else {
  const fallback = document.createElement('script');
  fallback.src = document.currentScript.dataset.localChart;
  fallback.onload = renderCharts;
  fallback.onerror = renderCharts;
  document.head.appendChild(fallback);
}
