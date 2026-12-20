const $=id=>document.getElementById(id);
let current=null, signature=null, pollTimer=null;
const pngs=[
 ['图2-1 · AI重绘稿','图2-1_AI重绘候选.png'],['图2-1 · 正文图件','图2-1_水-电级联数据库与知识图谱构建框架.png'],
 ['图2-2 · 正文纵向 PRISMA 图','图2-2_PRISMA筛选与语料构建流程.svg'],
 ['图2-3 · 全圆节点聚类候选','图2-3_全圆聚类候选.svg'],['图2-3 · 当前正文圆形布局','图2-3_共识核心网类别聚类拓扑.svg'],['图2-3 · 径向布局旧版','已替换_图2-3_径向布局版.svg'], ['图2-3 · 网格 PNG 旧版回退','已替换_图2-3_旧网格布局.png'], ['图2-4 · 理论与方法谱系','图2-4_理论与方法知识谱系核心拓扑网络.png'],['图2-5 · 级联传播子图','图2-5_级联传播实证核心子图.png'],['图2-6 · 冷却水回路','图2-6_冷却水回路简化闭环拓扑.png'],['图2-7 · 灾害情景与影响','图2-7_灾害情景与影响关联子图.png'],['图2-8 · 研究案例邻接','图2-8_研究案例邻接关系子图.png'],['图2-9 · 韧性策略拓扑','图2-9_韧性策略与优化方法子图核心拓扑.png'],['图2-10 · 策略类别与领域分布','图2-10_韧性策略类目与领域分布空白.png'],['图2-11 · 召回基线与误差','图2-11_召回基线与误差分解.png']
];
function esc(s){return String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function lightbox(src,caption){$('largeImage').src=src;$('largeCaption').textContent=caption;$('lightbox').hidden=false}
function renderFigures(){const box=$('figures');box.innerHTML='';if(!$('showOriginals').checked){box.innerHTML='<div class="empty">独立原图对照已隐藏。正文中的内嵌图仍显示。</div>';return} for(const [id,file] of pngs){const card=document.createElement('article');card.className='figure-card';card.dataset.search=(id+' '+file).toLowerCase();card.innerHTML=`<div class="fig-name">${esc(id)}　${esc(file.replace(/^图2-\d+_/, '').replace('.png',''))}</div><img loading="lazy" src="/figures/${encodeURIComponent(file)}" alt="${esc(id)}"><div class="fig-meta">仓库独立 PNG · ${esc(file)}</div>`;card.querySelector('img').onclick=()=>lightbox(card.querySelector('img').src,id+' · '+file);box.append(card)}}
function render(data){current=data;signature=data.mtime+'|'+data.id;$('docTitle').textContent=data.name;$('liveStatus').textContent='实时监视中';$('liveStatus').classList.remove('stale');const root=$('docContent');root.innerHTML='';let picCount=0,paraCount=0,tableCount=0;
 for(const b of data.blocks){if(b.type==='table'){tableCount++;const wrap=document.createElement('div');wrap.className='block table-block';let html='<table><tbody>';for(const row of b.rows)html+='<tr>'+row.map(c=>`<td>${esc(c)}</td>`).join('')+'</tr>';html+='</tbody></table>';wrap.innerHTML=html;root.append(wrap);continue}
  paraCount++;const el=document.createElement('div');el.className='block';el.dataset.search=(b.text||'').toLowerCase();
  if(/^Heading[1-6]/i.test(b.style||''))el.classList.add('heading');else if(/^Title|^章标题/i.test(b.style||''))el.classList.add('heading');else if(/^Heading[2-3]/i.test(b.style||''))el.classList.add('heading2');
  if(/^图2-\d+/.test(b.text||''))el.classList.add('caption');el.textContent=b.text||'';
  for(const key of b.images||[]){picCount++;const img=document.createElement('img');img.className='embedded';img.loading='lazy';img.src='/api/image/'+encodeURIComponent(data.id)+'/'+encodeURIComponent(key.split(':').slice(1).join(':'));img.alt='DOCX 内嵌图片';img.onclick=()=>lightbox(img.src,'DOCX 内嵌图片 · '+data.name);el.append(img)}
  if(!b.text&&!b.images?.length)continue;root.append(el)
 }
 $('countInfo').textContent=`正文段落 ${paraCount} · 表格 ${tableCount} · DOCX内嵌图片 ${picCount} · 图件对照卡片 ${pngs.length}`;applySearch();}
async function load(force=false){const id=$('docSelect').value;try{const res=await fetch('/api/document?id='+encodeURIComponent(id)+'&t='+Date.now(),{cache:'no-store'});const data=await res.json();if(data.error)throw Error(data.error);const sig=data.mtime+'|'+data.id;if(force||sig!==signature)render(data);else $('liveStatus').textContent='实时监视中'}catch(e){$('liveStatus').textContent='读取失败';$('liveStatus').classList.add('stale');$('docContent').innerHTML=`<div class="loading">${esc(e.message)}</div>`}}
function applySearch(){const q=$('searchBox').value.trim().toLowerCase();document.querySelectorAll('.doc-content .block').forEach(el=>el.classList.toggle('hidden',!!q&&!el.dataset.search.includes(q)));document.querySelectorAll('.figure-card').forEach(el=>el.style.display=!q||el.dataset.search.includes(q)?'':'none')}
$('docSelect').addEventListener('change',()=>load(true));$('refreshBtn').addEventListener('click',()=>load(true));$('searchBox').addEventListener('input',applySearch);$('showOriginals').addEventListener('change',renderFigures);$('closeLightbox').addEventListener('click',()=>$('lightbox').hidden=true);$('lightbox').addEventListener('click',e=>{if(e.target===$('lightbox'))$('lightbox').hidden=true});document.addEventListener('keydown',e=>{if(e.key==='Escape')$('lightbox').hidden=true});
renderFigures();load(true);pollTimer=setInterval(()=>load(false),1800);
