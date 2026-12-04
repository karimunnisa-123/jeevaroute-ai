let dashboardData = {households: [], shelters: [], vehicles: [], assignments: [], logs: [], stats: {}};
let activePage = 'overview';
let latestAllocationPreview = null;
let officialAlerts = [];
let selectedPreparednessSource = {source:'manual_demo'};
let lastPreparedness = null;
let fieldMapInstance = null;
let fieldMapLayers = null;
let fieldMapBounds = null;
const $ = (id) => document.getElementById(id);
const fmt = (n) => new Intl.NumberFormat('en-IN').format(Number(n || 0));
const speciesLabels = {cow:'Cows', buffalo:'Buffaloes', goat:'Goats', sheep:'Sheep', chicken:'Chickens', calf:'Calves', dog:'Dogs'};
const initials = (name='') => name.split(/\s+/).slice(0,2).map(x=>x[0]||'').join('').toUpperCase();
const escapeHtml = (value='') => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function toast(message, type='success') {
  const el = document.createElement('div'); el.className = `toast ${type === 'error' ? 'error' : ''}`; el.textContent = message;
  $('toastRegion').appendChild(el); setTimeout(()=>el.remove(), 3900);
}
async function api(url, options={}) {
  const response = await fetch(url, {headers:{'Content-Type':'application/json'}, ...options});
  const data = await response.json().catch(()=>({error:'Unexpected server response.'}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}

function navigate(page) {
  activePage = page;
  document.querySelectorAll('.page-section').forEach(el=>el.classList.remove('active'));
  $(`page-${page}`).classList.add('active');
  document.querySelectorAll('.nav-item').forEach(el=>el.classList.toggle('active', el.dataset.page===page));
  const names = {overview:'Command center', households:'Households', shelters:'Safe shelters', allocation:'Allocation lab', preparedness:'Live alerts & readiness', map:'Field map', operations:'Dispatch & recovery', agents:'Agent activity'};
  $('breadcrumbCurrent').textContent = names[page] || 'Command center';
  window.scrollTo({top:0,behavior:'smooth'});
  if(page==='preparedness' && !officialAlerts.length) loadOfficialAlerts(false);
  if(page==='map') setTimeout(renderFieldMap, 120);
}

function animalSummary(animals={}) {
  const entries = Object.entries(animals).filter(([,n])=>Number(n)>0);
  if (!entries.length) return '<span class="sub-cell">No counts recorded</span>';
  return `<div class="animal-tags">${entries.map(([species,count])=>`<span class="animal-tag">${escapeHtml(speciesLabels[species]||species)} · ${fmt(count)}</span>`).join('')}</div>`;
}
function statusPill(status) {
  const labels = {registered:'REGISTERED',proposal_pending:'PROPOSAL PENDING',proposed:'PROPOSED',approved:'APPROVED',approved_for_dispatch:'APPROVED',in_transit:'IN TRANSIT',arrived:'ARRIVED',at_shelter:'AT SHELTER',reunified:'REUNITED',cancelled:'CANCELLED'};
  return `<span class="status-pill ${escapeHtml(status||'registered')}">${labels[status]||String(status||'registered').replaceAll('_',' ').toUpperCase()}</span>`;
}
function renderHouseholdRows(list, target, mode='home') {
  if (!list.length) { $(target).innerHTML = `<tr><td colspan="${mode==='home'?6:6}" class="loading-cell">No households registered yet.</td></tr>`; return; }
  $(target).innerHTML = list.map(h=>{
    const unitTotal = Object.entries(h.animals||{}).reduce((sum,[s,n])=>sum+Number(n)*({cow:3,buffalo:4,goat:1,sheep:1,chicken:.2,calf:1.5,dog:.5}[s]||1),0);
    if(mode==='home') return `<tr><td><div class="owner-cell"><span class="owner-avatar">${escapeHtml(initials(h.owner_name))}</span><span><span class="owner-name">${escapeHtml(h.owner_name)}</span><span class="sub-cell">Case JR-${String(h.id).padStart(3,'0')}</span></span></div></td><td>${escapeHtml(h.village)}</td><td>${animalSummary(h.animals)}</td><td>${escapeHtml(h.special_needs||'—')}</td><td>${statusPill(h.status)}</td><td><button class="table-action" onclick="showHousehold(${h.id})">Details ↗</button></td></tr>`;
    return `<tr><td><div class="owner-cell"><span class="owner-avatar">${escapeHtml(initials(h.owner_name))}</span><span><span class="owner-name">${escapeHtml(h.owner_name)}</span><span class="sub-cell">JR-${String(h.id).padStart(3,'0')} · ${escapeHtml(h.contact||'No contact')}</span></span></div></td><td>${escapeHtml(h.village)}</td><td>${animalSummary(h.animals)}</td><td>${unitTotal.toFixed(1)}</td><td>${escapeHtml(h.special_needs||'No special notes')}</td><td>${h.owner_consent?'<span class="status-pill approved">RECORDED</span>':'<span class="status-pill proposed">NOT RECORDED</span>'}</td></tr>`;
  }).join('');
}
function drawMap() {
  const households = dashboardData.households || [], shelters = dashboardData.shelters || [], assignments = dashboardData.assignments || [];
  const x = lon => 60 + ((Number(lon)-82.10)/.25)*780;
  const y = lat => 55 + (1-(Number(lat)-16.50)/.25)*370;
  let markup = '';
  assignments.filter(a=>a.status!=='cancelled').forEach(a=>{
    const h=households.find(v=>v.id===a.household_id), s=shelters.find(v=>v.id===a.shelter_id);
    if(h&&s) markup += `<path class="route-line" d="M ${x(h.lon)} ${y(h.lat)} Q ${(x(h.lon)+x(s.lon))/2+10} ${(y(h.lat)+y(s.lat))/2-18} ${x(s.lon)} ${y(s.lat)}"/>`;
  });
  shelters.forEach(s=>{const px=x(s.lon),py=y(s.lat);markup+=`<circle class="map-point shelter" cx="${px}" cy="${py}" r="9"/><text class="map-label" x="${px+12}" y="${py-10}">${escapeHtml(s.name)}</text>`;});
  households.forEach(h=>{const px=x(h.lon),py=y(h.lat);markup+=`<circle class="map-point house" cx="${px}" cy="${py}" r="7"/><text class="map-label" x="${px+9}" y="${py+17}">${escapeHtml(h.owner_name.split(' ')[0])}</text>`;});
  $('mapOverlay').innerHTML=markup;
  $('mapHouseholdCount').textContent=households.length; $('mapShelterCount').textContent=shelters.length;
  $('mapEmpty').hidden=!!(households.length||shelters.length);
}
function renderShelters() {
  $('shelterCountLabel').textContent = `${dashboardData.shelters.length} shelters`;
  $('vehicleCountLabel').textContent = `${dashboardData.vehicles.length} vehicles`;
  $('shelterCards').innerHTML = dashboardData.shelters.map(s=>{
    const cap=Number(s.capacity_units||0), occ=Number(s.occupied_units||0), pct=cap?Math.min(100,occ/cap*100):0;
    const tags=[['Water',s.water_available],['Feed',s.feed_available],['Vet',s.vet_available]];
    return `<article class="shelter-card"><div class="shelter-card-top"><div><h3>⌂ ${escapeHtml(s.name)}</h3><p>${escapeHtml(s.village)} · Demo capacity</p></div><span class="data-count">${Math.max(0,cap-occ).toFixed(1)} units free</span></div><div class="capacity-row"><span>Listed capacity used</span><b>${occ.toFixed(1)} / ${cap.toFixed(1)} units</b></div><div class="capacity-bar"><span style="width:${pct}%"></span></div><div class="facility-tags">${s.species_supported.map(sp=>`<span class="facility-tag">${escapeHtml(speciesLabels[sp]||sp)}</span>`).join('')}${tags.map(([t,v])=>`<span class="facility-tag ${v?'':'off'}">${t} ${v?'listed':'unconfirmed'}</span>`).join('')}</div></article>`;
  }).join('') || '<div class="empty-state">No shelters recorded.</div>';
  $('vehicleCards').innerHTML = dashboardData.vehicles.map(v=>`<article class="vehicle-card"><div class="vehicle-symbol">⇄</div><div class="vehicle-main"><h3>${escapeHtml(v.name)}</h3><p>${escapeHtml(v.driver||'Driver not listed')} · Capacity ${Number(v.capacity_units).toFixed(1)} units</p></div><span class="available-label ${v.available?'':'busy'}">${v.available?'AVAILABLE':'ALLOCATED'}</span></article>`).join('') || '<div class="empty-state">No vehicles recorded.</div>';
}
function renderAssignments() {
  $('assignmentCountLabel').textContent=`${dashboardData.assignments.length} cases`;
  if(!dashboardData.assignments.length){$('assignmentRows').innerHTML='<tr><td colspan="5" class="loading-cell">No proposals yet. Run the AI coordination workflow to generate reviewable matches.</td></tr>';return;}
  $('assignmentRows').innerHTML=dashboardData.assignments.map(a=>{
    let action='';
    const next={proposed:['approved','Review & approve'],approved:['in_transit','Mark in transit'],in_transit:['arrived','Confirm arrival'],arrived:['reunified','Confirm reunification']}[a.status];
    if(next) action=`<button class="table-action" onclick="updateAssignment(${a.id},'${next[0]}')">${next[1]} →</button>`;
    else action='<span class="sub-cell">Case closed</span>';
    return `<tr><td><span class="owner-name">${escapeHtml(a.owner_name)}</span><span class="sub-cell">JR-${String(a.household_id).padStart(3,'0')} · ${escapeHtml(a.village)}</span></td><td>${escapeHtml(a.shelter_name)}</td><td>${escapeHtml(a.vehicle_name)}</td><td>${statusPill(a.status)}</td><td><button class="table-action" onclick="showPlan(${a.id})">AI plan ↗</button><br/>${action}</td></tr>`;
  }).join('');
}
function renderLogs() {
  if(!dashboardData.logs.length){$('agentLogs').innerHTML='<div class="empty-state">Agent activity will appear here after a coordination run.</div>';return;}
  $('agentLogs').innerHTML=dashboardData.logs.map(log=>`<div class="activity-item"><div class="activity-time">${new Date(log.created_at.replace(' ','T')+'Z').toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})}</div><div><div class="activity-name">${escapeHtml(log.agent_name)}</div><div class="activity-message">${escapeHtml(log.message)}</div></div><span class="activity-level ${log.level==='warning'?'warning':''}">${log.level==='warning'?'REVIEW':'RECORDED'}</span></div>`).join('');
}
function renderAlert() {
  const alert=dashboardData.alert||{};
  $('alertText').textContent=alert.alert_text||'No scenario configured.';
  $('alertSeverityTag').textContent=(alert.alert_severity||'Watch').toUpperCase();
  $('alertSubtext').textContent='Manual scenario input only · Cross-check any real warning with official district and disaster-management authorities.';
}
function renderAll() {
  const st=dashboardData.stats||{};
  $('metricHouseholds').textContent=fmt(st.households);$('metricAnimals').textContent=fmt(st.animals);$('metricShelters').textContent=fmt(st.shelters);$('metricVehicles').textContent=fmt(st.available_vehicles);
  $('navHouseholdCount').textContent=String(st.households||0).padStart(2,'0');
  $('hhTotal').textContent=fmt(st.households);$('hhAnimals').textContent=fmt(st.animals);$('hhReview').textContent=fmt(dashboardData.households.filter(h=>!h.owner_consent).length);
  $('householdCountLabel').textContent=`${dashboardData.households.length} records`;
  renderHouseholdRows(dashboardData.households.slice(0,6),'homeHouseholdRows','home');
  renderHouseholdRows(dashboardData.households,'allHouseholdRows','all');
  renderShelters();renderAssignments();renderLogs();renderAlert();drawMap();
  if(activePage==='map') setTimeout(renderFieldMap, 80);
}
async function loadDashboard() {
  try {dashboardData=await api('/api/dashboard');renderAll();}
  catch(e){toast(`Couldn't load local data: ${e.message}`,'error');}
}
function openHouseholdModal(){ $('householdModal').showModal(); }
function openAlertModal(){ $('alertSeverity').value=dashboardData.alert?.alert_severity||'Watch';$('alertDescription').value=dashboardData.alert?.alert_text||'';$('alertModal').showModal(); }
function closeModal(id){$(id).close();}
function startVoiceCapture(){
  const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!Speech){toast('Voice input is not supported in this browser. You can type the transcript instead.','error');return;}
  const recognition=new Speech();recognition.lang=$('voiceLanguage')?.value||'en-IN';recognition.interimResults=false;recognition.maxAlternatives=1;
  toast('Listening… Speak animal counts clearly.');
  recognition.onresult=(event)=>{const text=event.results[0][0].transcript;$('animalMessage').value=($('animalMessage').value+' '+text).trim();};
  recognition.onerror=()=>toast('Voice capture did not complete. Please type the inventory.','error');recognition.start();
}
async function submitHousehold(){
  const form=$('householdForm');if(!form.reportValidity())return;const f=new FormData(form);
  const animals={};['cow','buffalo','goat','sheep','chicken','dog'].forEach(k=>{const n=Number(f.get(k)||0);if(n>0)animals[k]=n;});
  const payload={owner_name:f.get('owner_name'),village:f.get('village'),contact:f.get('contact'),lat:f.get('lat'),lon:f.get('lon'),animals,animal_message:f.get('animal_message'),special_needs:f.get('special_needs'),owner_consent:f.get('owner_consent')==='on'};
  try{await api('/api/households',{method:'POST',body:JSON.stringify(payload)});closeModal('householdModal');form.reset();await loadDashboard();toast('Household added to the simulated response registry.');}
  catch(e){toast(e.message,'error');}
}
async function saveAlert(){
  try{await api('/api/alert',{method:'POST',body:JSON.stringify({severity:$('alertSeverity').value,alert_text:$('alertDescription').value})});closeModal('alertModal');await loadDashboard();toast('Scenario updated. It remains unverified demo input.');}
  catch(e){toast(e.message,'error');}
}
async function runCoordination(){
  navigate('allocation');
  await previewAllocation();
}

function renderAllocationPreview(result){
  latestAllocationPreview = result;
  const summary=result.summary||{};
  $('allocationConsidered').textContent=fmt(summary.households_considered);
  $('allocationProposed').textContent=fmt(summary.proposed);
  $('allocationHeld').textContent=fmt(summary.unallocated);
  $('allocationUnits').textContent=Number(summary.total_animal_units_allocated||0).toFixed(1);
  $('allocationMethod').textContent=`${result.algorithm||'Optimization'} · ${result.search_states==null?'bounded search':fmt(result.search_states)+' search states'} · preview only`;
  $('allocationQuality').textContent=`Avg fit ${Number(summary.average_match_quality||0).toFixed(3)}`;
  $('allocationObjective').textContent=result.objective||'Maximize service coverage, then care-attention points and match quality.';
  const rows=result.assignments||[];
  $('allocationRows').innerHTML=rows.length?rows.map(a=>{
    const flags=(a.care_attention?.flags||[]).map(x=>`<span class="allocation-tag">${escapeHtml(x)}</span>`).join('');
    const reasons=(a.reasons||[]).slice(0,3).map(escapeHtml).join(' · ');
    return `<tr><td><strong>${escapeHtml(a.owner_name)}</strong><span class="sub-cell">JR-${String(a.household_id).padStart(3,'0')} · ${escapeHtml(a.village)}</span><span class="allocation-tags">${flags||'<span class="allocation-tag neutral">Standard review</span>'}</span></td><td><strong>${escapeHtml(a.shelter_name)}</strong><span class="sub-cell">${escapeHtml(a.shelter_village||'')}</span></td><td><strong>${escapeHtml(a.vehicle_name)}</strong><span class="sub-cell">${Number(a.animal_units).toFixed(1)} demo units</span></td><td><strong>${Number(a.quality_score).toFixed(3)}</strong><span class="sub-cell">Shelter ${Number(a.shelter_score).toFixed(3)} · vehicle ${Math.round(Number(a.vehicle_fit_score)*100)}%</span></td><td><span class="allocation-explanation">${reasons}</span></td></tr>`;
  }).join(''):'<tr><td colspan="5" class="loading-cell">No feasible assignments in this snapshot.</td></tr>';
  const unassigned=result.unallocated||[];
  $('allocationUnallocatedCount').textContent=`${unassigned.length} cases`;
  $('allocationUnallocated').innerHTML=unassigned.length?unassigned.map(x=>`<article class="unassigned-item"><div><strong>${escapeHtml(x.owner_name)}</strong><span class="sub-cell">JR-${String(x.household_id).padStart(3,'0')} · ${escapeHtml(x.village||'')}</span></div><p>${escapeHtml(x.reason)}</p><small>${escapeHtml(x.care_attention?.label||'Human review')} · ${Number(x.care_attention?.points||0)} care-attention points</small></article>`).join(''):'<div class="empty-state">Every eligible case received a feasible proposal in this simulation preview.</div>';
  $('applyAllocationBtn').disabled=!rows.length;
}
async function previewAllocation(){
  const btn=document.querySelector('[onclick="previewAllocation()"]');
  if(btn){btn.disabled=true;btn.textContent='Analyzing…';}
  try{const result=await api('/api/optimization-preview',{method:'POST',body:'{}'});renderAllocationPreview(result);await loadDashboard();toast(`Preview complete: ${result.summary.proposed} feasible, ${result.summary.unallocated} held for review.`);}
  catch(e){toast(e.message,'error');}
  finally{if(btn){btn.disabled=false;btn.textContent='↻ Refresh preview';}}
}
async function applyAllocation(){
  if(!latestAllocationPreview||!(latestAllocationPreview.assignments||[]).length){toast('Run a preview with at least one feasible case first.','error');return;}
  if(!confirm('Apply this optimization by replacing only unapproved proposals? Approved, in-transit and arrived cases stay locked. This changes the demo dispatch queue.'))return;
  const btn=$('applyAllocationBtn');btn.disabled=true;btn.textContent='Applying…';
  try{const result=await api('/api/optimization-apply',{method:'POST',body:'{}'});latestAllocationPreview=null;await loadDashboard();navigate('operations');toast(`Optimized plan applied: ${result.created} proposals · ${result.manual_review} cases held for review.`);}
  catch(e){toast(e.message,'error');}
  finally{btn.disabled=false;btn.textContent='Apply optimized plan →';}
}

async function updateAssignment(id,status){
  try{await api(`/api/assignments/${id}/status`,{method:'POST',body:JSON.stringify({status})});await loadDashboard();toast(`Case updated: ${status.replaceAll('_',' ')}.`);}
  catch(e){toast(e.message,'error');}
}
async function loadAdminStatus(){
  try{
    const status=await api('/api/admin/status');
    const panel=$('adminTools');
    if(panel) panel.hidden=!status.demo_reset_enabled;
  }catch(_){
    const panel=$('adminTools');
    if(panel) panel.hidden=true;
  }
}
async function resetDemo(){
  const token=window.prompt('Enter the administrator reset token. This action permanently clears current demo records and restores the fictional starter dataset.');
  if(!token)return;
  if(!confirm('Confirm demo reset? Current demo households, assignments and activity history will be deleted.'))return;
  try{
    await api('/api/reset-demo',{method:'POST',headers:{'Content-Type':'application/json','X-Admin-Token':token},body:'{}'});
    await loadDashboard();toast('Fictional demo dataset restored.');navigate('overview');
  }catch(e){toast(e.message,'error');}
}
function showPlan(id){
  const a=dashboardData.assignments.find(x=>x.id===id);if(!a)return;
  let plan={};try{plan=JSON.parse(a.plan_json||'{}')}catch(_){plan={};}
  $('detailTitle').textContent=`AI coordination plan · JR-${String(a.household_id).padStart(3,'0')}`;
  const matches=(plan.matching||[]).map((m,i)=>`<div class="detail-box detail-wide"><small>MATCH ${i+1} · SCORE ${Number(m.score).toFixed(3)} · APPROX. STRAIGHT-LINE DISTANCE ${m.distance_km_approx} KM</small><strong>${escapeHtml(m.shelter.name)}</strong><p>${(m.reasons||[]).map(escapeHtml).join(' · ')}</p></div>`).join('')||'<div class="detail-box detail-wide"><p>No compatible shelter matched the current rules.</p></div>';
  const checklist=(plan.recovery?.checklist||[]).map(x=>`<li>${escapeHtml(x)}</li>`).join('');
  const caveat=plan.logistics?.caveat||plan.logistics?.reason||'No dispatch proposal created.';
  const resource=plan.resource_allocation||{};const attention=resource.care_attention||{};
  const allocationInfo=resource.algorithm?`<div class="detail-box detail-wide"><small>GLOBAL RESOURCE OPTIMIZATION</small><strong>${escapeHtml(resource.algorithm)}</strong><p>${escapeHtml(resource.objective||'')}</p><p>${(attention.flags||[]).map(escapeHtml).join(' · ')}</p><small>${escapeHtml(attention.disclaimer||'Care-attention flags are not medical triage.')}</small></div>`:'';
  $('detailBody').innerHTML=`<div class="detail-list"><div class="detail-box"><small>WORKFLOW STATUS</small><strong>${escapeHtml(plan.workflow_status||'manual_review_required')}</strong></div><div class="detail-box"><small>HUMAN APPROVAL</small><strong>Required before action</strong></div>${allocationInfo}<div class="detail-box detail-wide"><small>SHELTER MATCH EXPLANATIONS</small>${matches}</div><div class="detail-box detail-wide"><small>LOGISTICS CAVEAT</small><p>${escapeHtml(caveat)}</p></div><div class="detail-box detail-wide"><small>RECOVERY CHECKLIST</small><ul class="plan-checklist">${checklist||'<li>Checklist not available</li>'}</ul></div><div class="detail-box detail-wide"><small>ALERT SOURCE STATUS</small><p>${escapeHtml(plan.alert?.source_status||'Not available')}</p></div></div>`;
  $('detailModal').showModal();
}

function showHousehold(id){
  const h=dashboardData.households.find(x=>x.id===id);if(!h)return;
  $('detailTitle').textContent=h.owner_name;
  const animals=Object.entries(h.animals||{}).map(([s,n])=>`${speciesLabels[s]||s}: ${n}`).join(' · ')||'No animal counts';
  $('detailBody').innerHTML=`<div class="detail-list"><div class="detail-box"><small>CASE ID</small><strong>JR-${String(h.id).padStart(3,'0')}</strong></div><div class="detail-box"><small>STATUS</small><strong>${escapeHtml(h.status.replaceAll('_',' ').toUpperCase())}</strong></div><div class="detail-box"><small>VILLAGE / AREA</small><strong>${escapeHtml(h.village)}</strong></div><div class="detail-box"><small>CONTACT</small><strong>${escapeHtml(h.contact||'Not provided')}</strong></div><div class="detail-box detail-wide"><small>ANIMAL INVENTORY</small><strong>${escapeHtml(animals)}</strong></div><div class="detail-box detail-wide"><small>SPECIAL CARE NOTES</small><p>${escapeHtml(h.special_needs||'No notes supplied.')}</p></div><div class="detail-box"><small>OWNER CONSENT RECORDED</small><strong>${h.owner_consent?'Yes':'No'}</strong></div><div class="detail-box"><small>DEMO COORDINATES</small><strong>${Number(h.lat).toFixed(3)}, ${Number(h.lon).toFixed(3)}</strong></div></div>`;
  $('detailModal').showModal();
}


function renderOfficialAlerts(data){
  officialAlerts=data.items||[];
  const meta=`${data.source} · Fetched ${data.fetched_at?new Date(data.fetched_at).toLocaleString():'time unavailable'} · ${data.total_returned} alert(s)`;
  $('officialFeedMeta').textContent=meta;
  if(!officialAlerts.length){
    $('officialAlertsList').innerHTML='<div class="empty-state">No alerts matched this filter. Try a broader keyword or open the official SACHET portal.</div>';
    return;
  }
  $('officialAlertsList').innerHTML=officialAlerts.map((a,i)=>{
    const severity=String(a.severity||'Unspecified').toLowerCase();
    const published=a.published?new Date(a.published).toLocaleString():escapeHtml(a.published_raw||'Publication time not parsed');
    const link=a.link?`<a href="${escapeHtml(a.link)}" target="_blank" rel="noopener">Original bulletin ↗</a>`:'<span class="sub-cell">Original link not present in feed item</span>';
    return `<article class="official-alert-card"><div class="official-alert-top"><span class="alert-severity ${escapeHtml(severity)}">${escapeHtml(a.severity||'Unspecified')}</span><small>${published}</small></div><h3>${escapeHtml(a.title)}</h3><p class="official-alert-area">${escapeHtml(a.area||a.event||'Area not parsed from feed')}</p><p class="official-alert-description">${escapeHtml(a.description||'No description supplied in this feed item.')}</p><div class="official-alert-actions">${link}<button class="table-action" onclick="prepareFromOfficialAlert(${i})">Build preparedness brief →</button></div></article>`;
  }).join('');
}
async function loadOfficialAlerts(force=true){
  const list=$('officialAlertsList');
  if(list)list.innerHTML='<div class="empty-state">Contacting NDMA SACHET RSS feed…</div>';
  const query=$('alertSearch')?.value?.trim()||'';
  try{
    const params=new URLSearchParams();if(query)params.set('q',query);if(force)params.set('refresh','1');
    const data=await api(`/api/official-alerts?${params.toString()}`);
    renderOfficialAlerts(data);
    toast(`Fetched ${data.total_returned} official alert item(s). Review original bulletins before action.`);
  }catch(e){
    if(list)list.innerHTML=`<div class="empty-state"><strong>Live feed unavailable.</strong><br/>${escapeHtml(e.message)}<br/><a href="https://sachet.ndma.gov.in/" target="_blank" rel="noopener">Open NDMA SACHET portal ↗</a></div>`;
    $('officialFeedMeta').textContent='No live feed data fetched. No alert has been inferred.';
    toast(e.message,'error');
  }
}
function prepareFromOfficialAlert(index){
  const alert=officialAlerts[index];if(!alert)return;
  selectedPreparednessSource={source:'ndma_sachet',alert_id:alert.id,language:$('preparednessLanguage').value,alert};
  generatePreparedness('ndma_sachet',selectedPreparednessSource);
}
async function generatePreparedness(source='manual_demo',override=null){
  const language=$('preparednessLanguage')?.value||'en';
  const payload=override?{source:override.source,alert_id:override.alert_id,language}:{source,language};
  try{
    const result=await api('/api/preparedness',{method:'POST',body:JSON.stringify(payload)});
    selectedPreparednessSource=override?{...override,language}:{source,language};
    lastPreparedness=result;renderPreparedness(result);
    toast('Preparedness brief generated. Check all gaps with authorized responders.');
  }catch(e){toast(e.message,'error');}
}
function generatePreparednessFromCurrent(){
  if(!lastPreparedness){generatePreparedness('manual_demo');return;}
  if(selectedPreparednessSource.source==='ndma_sachet')generatePreparedness('ndma_sachet',selectedPreparednessSource);
  else generatePreparedness('manual_demo');
}
function renderPreparedness(result){
  const s=result.summary||{};
  $('preparednessTitle').textContent=result.title||'Animal-inclusive readiness brief';
  $('preparednessSource').textContent=`${result.source_label||'Preparedness Agent'} · ${result.hazard_category||'General'} · ${result.severity||'Unspecified'} · ${new Date(result.generated_at).toLocaleString()}`;
  $('prepHouseholds').textContent=fmt(s.households);$('prepAnimals').textContent=fmt(s.animals);
  $('prepCompleteness').textContent=`${fmt(s.record_completeness_percent)}%`;
  $('prepCapacity').textContent=Number(s.shelter_capacity_units_free_demo||0).toFixed(1);
  $('preparednessGaps').innerHTML=(result.gaps||[]).map(g=>`<article class="prep-gap ${escapeHtml(g.level)}"><div><span>${escapeHtml(g.level.toUpperCase())}</span><strong>${escapeHtml(g.title)}</strong></div><p>${escapeHtml(g.detail)}</p></article>`).join('')||'<div class="empty-state">No reported gaps.</div>';
  $('preparednessActions').innerHTML=(result.actions||[]).map((a,i)=>`<article class="prep-action"><span>${String(i+1).padStart(2,'0')}</span><p>${escapeHtml(a.text)}</p></article>`).join('')||'<div class="empty-state">No checklist generated.</div>';
  $('preparednessDisclaimer').textContent=result.disclaimer||'General planning prompts only. Human review required.';
}
function readPreparednessAloud(){
  if(!lastPreparedness){toast('Generate a preparedness brief first.','error');return;}
  if(!('speechSynthesis' in window)){toast('Text-to-speech is unavailable in this browser.','error');return;}
  window.speechSynthesis.cancel();
  const lang=lastPreparedness.language==='te'?'te-IN':lastPreparedness.language==='hi'?'hi-IN':'en-IN';
  const text=[lastPreparedness.title,...(lastPreparedness.actions||[]).map(a=>a.text),lastPreparedness.disclaimer].join('. ');
  const utterance=new SpeechSynthesisUtterance(text);utterance.lang=lang;utterance.rate=.92;
  window.speechSynthesis.speak(utterance);
}
function downloadPreparednessReport(){
  if(!lastPreparedness){toast('Generate a preparedness brief before exporting.','error');return;}
  const p=lastPreparedness,s=p.summary||{};
  const rows=[['JeevaRoute AI — Preparedness Brief'],['Source',p.source_label],['Hazard',p.hazard_category],['Severity',p.severity],['Generated',p.generated_at],['Households',s.households],['Animals',s.animals],['Record completeness %',s.record_completeness_percent],['Free demo shelter units',s.shelter_capacity_units_free_demo],['Available demo vehicle units',s.available_vehicle_capacity_units_demo],[],['GAPS'],...((p.gaps||[]).map(g=>[g.level,g.title,g.detail])),[],['ACTIONS'],...((p.actions||[]).map((a,i)=>[i+1,a.text])),[],['Disclaimer',p.disclaimer]];
  const csv=rows.map(row=>row.map(value=>`"${String(value??'').replaceAll('"','""')}"`).join(',')).join('\r\n');
  const blob=new Blob([csv],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='jeevaroute-preparedness-brief.csv';a.click();URL.revokeObjectURL(url);
}

async function renderFieldMap(){
  if(!window.L){$('fieldMapFallback').hidden=false;$('fieldMapFallback').textContent='Leaflet did not load. Check internet access; the command-centre schematic map is still available.';return;}
  let data;
  try{data=await api('/api/field-map');}catch(e){$('fieldMapFallback').hidden=false;$('fieldMapFallback').textContent=e.message;return;}
  if(!fieldMapInstance){
    fieldMapInstance=L.map('fieldMap',{scrollWheelZoom:false}).setView([16.62,82.21],10);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>'}).addTo(fieldMapInstance);
    fieldMapLayers=L.layerGroup().addTo(fieldMapInstance);
  }
  fieldMapLayers.clearLayers();const bounds=[];
  (data.assignments||[]).forEach(a=>{
    const h=[Number(a.household_lat),Number(a.household_lon)],s=[Number(a.shelter_lat),Number(a.shelter_lon)];
    const line=L.polyline([h,s],{color:a.status==='proposed'?'#b58a45':'#367e62',weight:3,dashArray:'7 8',opacity:.8}).bindTooltip('Assignment connector — not a road route');
    fieldMapLayers.addLayer(line);
  });
  (data.households||[]).forEach(h=>{
    const lat=Number(h.lat),lon=Number(h.lon);if(!Number.isFinite(lat)||!Number.isFinite(lon))return;
    const animalText=Object.entries(h.animals||{}).map(([k,v])=>`${speciesLabels[k]||k}: ${v}`).join(', ');
    const marker=L.circleMarker([lat,lon],{radius:8,color:'#315c9a',fillColor:'#d5e5ff',fillOpacity:.95,weight:2});
    marker.bindPopup(`<strong>${escapeHtml(h.owner_name)}</strong><br>${escapeHtml(h.village)}<br>${escapeHtml(animalText)}<br><small>Fictional demo household point</small>`);
    fieldMapLayers.addLayer(marker);bounds.push([lat,lon]);
  });
  (data.shelters||[]).forEach(s=>{
    const lat=Number(s.lat),lon=Number(s.lon);if(!Number.isFinite(lat)||!Number.isFinite(lon))return;
    const free=Math.max(0,Number(s.capacity_units)-Number(s.occupied_units));
    const facilities=[s.water_available?'Water listed':'Water unconfirmed',s.feed_available?'Feed listed':'Feed unconfirmed',s.vet_available?'Vet listed':'Vet unconfirmed'].join(' · ');
    const marker=L.circleMarker([lat,lon],{radius:10,color:'#28704e',fillColor:'#c9e5bd',fillOpacity:.95,weight:2});
    marker.bindPopup(`<strong>${escapeHtml(s.name)}</strong><br>${escapeHtml(s.village)}<br>${free.toFixed(1)} demo capacity units free<br>${escapeHtml(facilities)}<br><small>Fictional demo shelter point</small>`);
    fieldMapLayers.addLayer(marker);bounds.push([lat,lon]);
  });
  fieldMapBounds=bounds;
  if(bounds.length)fieldMapInstance.fitBounds(bounds,{padding:[35,35],maxZoom:12});
  $('fieldMapMeta').textContent=`${(data.households||[]).length} household points · ${(data.shelters||[]).length} shelter points · ${(data.assignments||[]).length} assignment connectors`;
  $('fieldMapFallback').hidden=true;setTimeout(()=>fieldMapInstance.invalidateSize(),80);
}
function fitFieldMap(){
  if(!fieldMapInstance){renderFieldMap();return;}
  if(fieldMapBounds?.length)fieldMapInstance.fitBounds(fieldMapBounds,{padding:[35,35],maxZoom:12});
  else fieldMapInstance.setView([16.62,82.21],10);
}

(function init(){
  const date=new Date();$('todayLabel').textContent=date.toLocaleDateString('en-US',{month:'short',day:'2-digit',year:'numeric'}).toUpperCase();
  loadDashboard();
  loadAdminStatus();
})();
