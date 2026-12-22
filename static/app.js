const $=id=>document.getElementById(id);
const fields=[["brightness","Brightness (0–255)"],["contrast","Contrast (σ)"],["sharpness","Laplacian var."],["high_frequency_mad","High-freq. MAD"],["dark_clipping_pct","Dark (%)"],["bright_clipping_pct","Bright (%)"],["jpeg_block_ratio","JPEG block ratio"],["entropy_bits","Entropy (bits)"]];
let rows=[],urls=[];
function el(tag,txt,cls){const node=document.createElement(tag);if(txt!==undefined)node.textContent=txt;if(cls)node.className=cls;return node;}
function histogram(canvas,values){const ctx=canvas.getContext("2d");canvas.width=768;canvas.height=120;const max=Math.max(...values,1);ctx.fillStyle="#007d78";values.forEach((v,i)=>{const h=v/max*110;ctx.fillRect(i*3,120-h,2,h);});}
function render(files){
  urls.forEach(URL.revokeObjectURL);urls=[];
  $("results").hidden=false;$("comparison").replaceChildren();$("cards").replaceChildren();
  const head=el("tr");["File","Dimensions",...fields.map(f=>f[1])].forEach(t=>head.append(el("th",t)));$("comparison").append(head);
  rows.forEach((r,i)=>{
    const card=el("article",undefined,"result-card");const details=el("div");
    const tr=el("tr");tr.append(el("td",r.filename));
    if(r.error){details.append(el("h3",r.filename),el("p",r.error,"warning"));const td=el("td",r.error);td.colSpan=fields.length+1;tr.append(td);card.append(details);}
    else {
      const m=r.metrics, dimensions=m.width+" × "+m.height;tr.append(el("td",dimensions));
      fields.forEach(([key])=>tr.append(el("td",m[key]??"—")));
      const img=el("img");img.alt=r.filename;const url=URL.createObjectURL(files[i]);urls.push(url);img.src=url;
      const metrics=el("div",undefined,"metrics");fields.forEach(([k,label])=>{let item=el("div",label,"metric");item.append(el("strong",m[k]??"—"));metrics.append(item);});
      const canvas=el("canvas");canvas.setAttribute("aria-label","Luminance histogram");canvas.setAttribute("role","img");histogram(canvas,r.histogram);
      details.append(el("h3",r.filename),el("p",dimensions+" · "+m.format+" · analyzed "+m.analyzed_width+" × "+m.analyzed_height),metrics,el("p","Luminance histogram · black → white"),canvas);
      m.warnings.forEach(w=>details.append(el("p",w,"warning")));card.append(img,details);
    }
    $("comparison").append(tr);$("cards").append(card);
  });
}
$("analyze").onclick=async()=>{const files=[...$("files").files];if(!files.length||files.length>8){$("status").textContent="Choose 1–8 images.";return;}if(files.some(f=>f.size>20*1024*1024)){$("status").textContent="Each file must be at most 20 MiB.";return;}const form=new FormData();files.forEach(f=>form.append("files",f));$("analyze").disabled=true;$("status").textContent="Analyzing…";try{const res=await fetch("/api/analyze",{method:"POST",body:form});if(!res.ok)throw Error("Request failed: "+res.status);rows=(await res.json()).results;render(files);$("status").textContent=rows.filter(r=>!r.error).length+" of "+rows.length+" images analyzed.";}catch(err){$("status").textContent=err.message;}finally{$("analyze").disabled=false;}};
function download(name,data,type){const url=URL.createObjectURL(new Blob([data],{type}));const a=el("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$("json").onclick=()=>download("image-diagnostics.json",JSON.stringify(rows,null,2),"application/json");
function csvCell(value){let s=String(value??"");if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';}
$("csv").onclick=()=>{const valid=rows.filter(r=>r.metrics);if(!valid.length)return;const keys=Object.keys(valid[0].metrics);const lines=[["filename",...keys],...valid.map(r=>[r.filename,...keys.map(k=>Array.isArray(r.metrics[k])?r.metrics[k].join("; "):r.metrics[k])])];download("image-diagnostics.csv",lines.map(r=>r.map(csvCell).join(",")).join("\n"),"text/csv");};
