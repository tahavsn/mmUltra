const $=s=>document.querySelector(s), main=$('main'), dialog=$('dialog')
const paths={
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 tray:'M4 13v7h16v-7 M12 3v12 M7 10l5 5 5-5',
 user:'M15.5 8a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M5 20a7 6 0 0 1 14 0',
 down:'M6 9l6 6 6-6', arrow:'M4 12h16 M13 5l7 7-7 7',back:'M20 12H4 M11 5l-7 7 7 7',
 search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0 M16 16l5 5',
 save:'M5 4q0-1 1-1h12q1 0 1 1v17l-7-5-7 5z', close:'M5 5l14 14 M19 5L5 19',
 play:'M7 4.5v15L19 12z', eye:'M2 12Q12-4 22 12 12 28 2 12z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0'
}
const icon=(key,size=18)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="${key==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[key]}"/></svg>`
const esc=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
document.querySelectorAll('[data-icon]').forEach(n=>n.insertAdjacentHTML('afterbegin',icon(n.dataset.icon)))
$('.avatar').innerHTML=icon('user',20)
const templates={
 slice:['Penguin Reveal','Puzzles','0:27','#ffb96a'],
 arena:['Wild League','Games','0:35','#bd96ff'],
 train:['The Train Jump','Education','0:40','#79f1c5'],
 race:['AI Racing','Games','0:56','#bd96ff'],
 orbit:['Musical Orbits','Music','0:26','#f790cc'],
 octopus:['Octopus Reveal','Puzzles','0:27','#ffb96a']
}
let data,category='All templates',query='',saved=new Set(JSON.parse(localStorage.saved||'[]')),timer,busy=false
async function api(url,body){
 const res=await fetch('/'+url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 const result=await res.json()
 if(!res.ok)throw Error(result.error||'Request failed')
 return result
}
function note(text,persist=false){
 clearTimeout(timer);$('#status').textContent=text
 if(!persist)timer=setTimeout(()=>$('#status').textContent='',4500)
}
function modal(title,content,wide=false){
 dialog.className=wide?'wide':''
 dialog.innerHTML=`<div class="row"><h2>${esc(title)}</h2><button aria-label="Close" id="close">${icon('close')}</button></div>${content}`
 $('#close').onclick=()=>dialog.close()
 if(!dialog.open)dialog.showModal()
}
dialog.onclose=()=>dialog.replaceChildren()
dialog.onclick=e=>{
 const r=dialog.getBoundingClientRect()
 if(e.target===dialog && (e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))dialog.close()
}
const textField=(label,name,value,len=32,required=true)=>`<label class="field">${label}<input name="${name}" value="${esc(value)}" maxlength="${len}" ${required?'required':''}></label>`
const num=(label,name,value,min,max,step=1)=>`<label class="field">${label}<input type="number" required name="${name}" min="${min}" max="${max}" step="${step}" value="${value}"></label>`
const tint=(label,name,value)=>`<label class="field">${label}<input type="color" name="${name}" value="${esc(value)}"></label>`
const select=(label,name,options)=>`<label class="field">${label}<select name="${name}">${Object.entries(options).map(([v,t])=>`<option value="${v}">${t}</option>`).join('')}</select></label>`
function updateProfile(){
 $('#creatorName').textContent=data.profile.handle||'Creator profile'
 if($('#cardText'))$('#cardText').textContent=data.profile.cta[$('#editor').elements.lang.value]+' · '+data.profile.seconds+'s'
}
$('#creator').onclick=()=>{
 const p=data.profile
 modal('Creator profile',`<p>Saved on this computer. Your closing card appears after the final scene.</p><form id="profile">
 ${textField('Handle (optional)','handle',p.handle,30,false)}
 ${textField('English call to action','en',p.cta.en)}
 ${textField('German call to action','de',p.cta.de)}
 <div class="row">${tint('Accent','accent',p.accent)}${num('Duration (seconds)','seconds',p.seconds,1,6,.1)}</div>
 <p class="error"></p><div class="actions"><button type="button" class="secondary" id="cancel">Cancel</button><button class="primary">Save profile</button></div></form>`)
 $('#cancel').onclick=()=>dialog.close()
 $('#profile').onsubmit=async e=>{
  e.preventDefault()
  const p=Object.fromEntries(new FormData(e.target))
  try{
   data.profile=await api('profile',{...p,seconds:+p.seconds,cta:{en:p.en,de:p.de}})
   updateProfile();dialog.close();note('Profile saved')
  }catch(err){$('.error').textContent=err.message}
 }
}
function library(){
 main.innerHTML=`<div class="top"><div><h1>Template library</h1><p>Choose a template to start creating your next video.</p></div>
 <label class="search">${icon('search',20)}<input type="search" aria-label="Search templates" placeholder="Search templates" value="${esc(query)}"></label></div>
 <div class="filters"></div><div class="grid"></div>`
 $('input[type=search]').oninput=e=>{query=e.target.value;cards()}
 cards()
}
function cards(){
 $('.filters').innerHTML=['All templates','Puzzles','Games','Education','Music','Saved'].map(x=>
 `<button class="chip ${x===category?'active':''} ${x==='Saved'?'saved':''}" aria-pressed="${x===category}" data-filter="${x}">${x==='Saved'?icon('save',16):''}${x}</button>`).join('')
 const list=Object.entries(templates).filter(([k,[t,c]])=>(category==='All templates'||category===c||category==='Saved'&&saved.has(k))&&
 (k+' '+t+' '+c+(k==='train'?' quiz explainer physics german english':'')).toLowerCase().includes(query.trim().toLowerCase()))
 $('.grid').innerHTML=list.map(([k,[title,cat,duration,color]])=>`<article class="card"><div class="visual">
 <a class="picture" href="#edit/${k}" aria-label="Edit ${title}"><img src="/${k}.jpg" alt=""><span class="badge">${duration}</span></a>
 <button class="star ${saved.has(k)?'on':''}" aria-label="Save ${title}" aria-pressed="${saved.has(k)}" data-star="${k}">${icon('save',17)}</button>
 ${data.available.includes(data.sources[k])?`<button class="play" aria-label="Play ${title}" data-play="${k}">${icon('play',17)}</button>`:''}
 </div><a class="meta" href="#edit/${k}"><div><h3>${title}</h3><p><span class="dot" style="--tone:${color}"></span>${cat} &nbsp;·&nbsp; ${k==='train'?'EN / DE':'60 fps'}</p></div>${icon('arrow',21)}</a></article>`).join('')||
 '<div class="empty"><h2>No templates here yet</h2><p>Try a different search or save a template with the bookmark.</p><button class="secondary" data-filter="All templates">Show all templates</button></div>'
}
function play(title,url,key){
 modal(title,`<video controls autoplay playsinline src="${url}"></video>`+(key?`<a class="primary" href="#edit/${key}">Use template ${icon('arrow')}</a>`:`<a download href="${url}" class="primary">${icon('tray')} Download MP4</a>`))
}
main.onclick=e=>{
 const b=e.target.closest('button')
 if(!b)return
 const {filter,star,play:k,watch}=b.dataset
 if(filter){category=filter;if(filter==='All templates'){query='';$('input[type=search]').value=''}cards()}
 if(star){saved.has(star)?saved.delete(star):saved.add(star);localStorage.saved=JSON.stringify([...saved]);cards()}
 if(k)play(templates[k][0],'/video/'+data.sources[k]+'.mp4',k)
 if(watch){const x=data.exports.find(x=>x.id===watch);play(templates[x.key][0],output(x))}
}
const output=x=>'/output/'+x.id+'/'+x.file
function exportsView(){
 main.innerHTML='<div class="top"><div><h1>My exports</h1><p>Videos created in Studio on this computer.</p></div><a class="primary" href="#templates">Browse templates</a></div>'+
 (data.exports.map(x=>`<article class="panel export"><img src="/${x.key}.jpg" alt=""><div><h3>${templates[x.key][0]}</h3>
 <p>${new Date(x.created*1000).toLocaleString()} · ${x.seconds.toFixed(1)}s · ${x.lang.toUpperCase()} ${x.card?'· Closing card':''}</p></div>
 <div class="actions">${x.key==='train'?`<a download href="${output(x).replace('.mp4','.srt')}">SRT</a>`:''}<button class="secondary" data-watch="${x.id}">${icon('play',14)} Play</button><a class="primary" download href="${output(x)}">${icon('tray')} MP4</a></div></article>`).join('')||
 '<div class="empty"><h2>No exports yet</h2><p>Pick a template and export your first video.</p></div>')
}
function editor(key){
 const cfg=data.defaults[key]
 let fields=''
 if('question' in cfg)fields=textField('Prompt after “Can you”','question',cfg.question,24)+textField('Answer','answer',cfg.answer,18)+
 num('Reveal duration (seconds)','hold',cfg.hold,.5,5,.1)+'<label class="field">Replace artwork (optional)<input type="file" id="art" accept="image/png,image/jpeg,image/webp"></label><small>Use your own image. It will be cropped to a square.</small>'
 if(key==='train')fields=select('Format','mode',{quiz:'Prediction quiz',explainer:'Direct explainer'})+num('Narration speed (%)','pace',100,85,115)
 if(key==='arena')fields=num('Starting lives','lives',3,1,5)+num('Speed','speed',310,180,700)+num('Simulation seed','seed',31,0,9999)
 if(key==='race')fields=num('Training rounds to show','rounds',6,2,6)
 if(key==='orbit')fields=num('Frames per beat','tick_frames',12,8,30)+tint('Inner ring color','color',cfg.color)
 main.innerHTML=`<a class="back" href="#templates">${icon('back')} Template library</a><div class="edit"><div id="sample"></div>
 <form class="panel" id="editor"><h2>${templates[key][0]}</h2><p>Vertical · 1080 × 1920</p>
 ${fields}${select(key==='train'?'Language':'Closing card language','lang',{en:'English',de:'Deutsch'})}
 <label class="check"><input type="checkbox" name="card" checked> Include closing card</label>
 <div class="row"><small id="cardText"></small><button type="button" id="change">Edit profile</button></div>
 <div class="actions section"><button class="secondary" name="preview" type="submit">${icon('eye')} Preview frames</button><button class="primary" name="export" type="submit">${icon('tray')} Export MP4</button></div>
 <p class="section"><small>Preview checks the content. The closing card is added at export. Keep Studio running until the render finishes.</small></p></form></div>`
 const form=$('#editor'), el=form.elements
 function sample(){
  let source=data.sources[key]
  if(key==='train')source='train-jump'+(el.mode.value==='quiz'?'':'-explainer')+'-'+el.lang.value
  $('#sample').innerHTML=data.available.includes(source)?`<video controls playsinline preload="auto" src="/video/${source}.mp4#t=0.15"></video><p>Original example</p>`:
   `<img class="still" src="/${key}.jpg" alt=""><p>Generate preview frames to check your settings.</p>`
  updateProfile()
 }
 sample()
 el.lang.onchange=sample
 if(key==='train')el.mode.onchange=sample
 $('#change').onclick=()=>$('#creator').click()
 form.onsubmit=async e=>{
  e.preventDefault()
  if(busy)return note('A render is already running.')
  const options={}
  for(const [k,v] of Object.entries(cfg))options[k]=typeof v==='number'?Number(el[k].value):el[k].value
  try{
   const file=$('#art')?.files[0]
   const image=file?await jpeg(file):null
   const job=await api('render',{key,options,image,lang:el.lang.value,card:el.card.checked,preview:e.submitter===el.preview})
   follow(job)
  }catch(err){note(err.message)}
 }
}
async function jpeg(file){
 const img=await createImageBitmap(file),size=Math.min(img.width,img.height),canvas=document.createElement('canvas')
 canvas.width=canvas.height=1024
 canvas.getContext('2d').drawImage(img,(img.width-size)/2,(img.height-size)/2,size,size,0,0,1024,1024)
 img.close()
 return canvas.toDataURL('image/jpeg',.92).split(',')[1]
}
async function follow(job){
 busy=true
 try{
  while(job.state==='busy'){
   note(job.stage+' · '+templates[job.key][0],true)
   await new Promise(resolve=>setTimeout(resolve,900))
   job=await api('job')
  }
  note('')
  if(job.state==='error')throw Error(job.stage)
  if(job.preview)modal('Frame preview',`<img src="/output/${job.id}/preview.jpg" alt="Rendered frames"><p>Review the content before exporting.</p>`,true)
  else{
   data.exports=(await api('data')).exports
   const item=data.exports.find(x=>x.id===job.id)
   if(location.hash==='#exports')exportsView()
   play('Export ready',output(item))
  }
 }catch(err){note(err.message)}finally{busy=false}
}
function route(){
 if(dialog.open)dialog.close()
 const [page,key]=location.hash.slice(1).split('/')
 document.querySelectorAll('nav a').forEach(n=>n.classList.toggle('active',n.hash===(page==='exports'?'#exports':'#templates')))
 if(page==='exports')exportsView()
 else if(page==='edit'&&Object.hasOwn(templates,key))editor(key)
 else library()
 scrollTo(0,0)
}
api('data').then(result=>{
 data=result;updateProfile();route();window.onhashchange=route
 if(data.job.state==='busy')follow(data.job)
}).catch(err=>note(err.message,true))
