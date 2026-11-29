const directionAction = stAction;
const directionFrame = window.renderAt;
const directionStage = document.getElementById('stage');
const directionPerson = document.getElementById('person');
directionStage.dataset.directionStyle = FILM.matching?.style?.id || '';

function directionBeat(time, beat, mode, index) {
  const reveal = stC((time-beat.at)/.30);
  const q = stR(time,beat.at,.22);
  const elapsed = Math.max(0,time-beat.at);
  const shake = Math.sin(elapsed*2*Math.PI*10)*Math.pow(Math.max(0,1-elapsed/.30),2);
  const style = mode==='write'
    ? `clip-path:inset(-10px ${100-100*reveal}% -16px 0);opacity:${reveal>0?1:0}`
    : `opacity:${q};transform:translate(${mode==='shake'?23*shake:0}px,${(1-q)*23}px) rotate(${mode==='shake'?3.8*shake:mode==='tickets'?(index%2?3:-3):0}deg) scale(${.82+.18*q})`;
  return `<span style="${style}">${stEsc(beat.text)}</span>`;
}

stAction = function(time,scene) {
  const selection = scene.direction;
  if (!selection || selection.motion==='native') return directionAction(time,scene);
  if (selection.motion==='connect') {
    const cue=scene.data.linkAt??scene.data.fitAt??scene.start+.75;
    const first=stR(time,scene.at??scene.start,.25), second=stR(time,cue,.35);
    return `<div class="dr-connect"><b style="opacity:${first}">${stEsc(scene.data.left)}</b>
      <i style="transform:scaleY(${second})"></i><b style="opacity:${second}">${stEsc(scene.data.right)}</b></div>`;
  }
  if (!selection.beats.length) return directionAction(time,scene);
  return `<div class="dr-words dr-${selection.motion}">${selection.beats.map((beat,index)=>directionBeat(time,beat,selection.motion,index)).join('')}</div>`;
};

window.renderAt = async function(time) {
  await directionFrame(time);
  const scene=(FILM.semanticScenes||[]).find(item=>time>=item.start&&time<item.end);
  const cue=scene?.direction?.reaction;
  if (!cue || !directionStage.dataset.directionStyle || (scene.presenter?.mode??(scene.layout==='presenter'?'full':'window'))!=='full') return;
  const lift=stR(time,cue.at,.19)*stR(cue.end-time,0,.18);
  if(lift>0) directionPerson.style.transform=`scale(${Math.max(cameraAt(time),1+(cue.amount??.06)*lift)})`;
};
