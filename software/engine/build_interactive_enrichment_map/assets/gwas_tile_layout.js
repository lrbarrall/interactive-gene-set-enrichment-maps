/* Deterministic rectangle packing. Layout uses measured tile bounds, not gene statistics. */
function packPathwayTiles(items, selectedId, bounds, gap = 24) {
  const selected = items.find(item => item.id === selectedId);
  if (!selected) return new Map();
  const cx = (bounds.x0 + bounds.x1) / 2;
  const cy = (bounds.y0 + bounds.y1) / 2;
  const placed = [];
  const output = new Map();
  const conflicts = (x, y, item) => placed.some(other =>
    Math.abs(x - other.x) < (item.width + other.width) / 2 + gap &&
    Math.abs(y - other.y) < (item.height + other.height) / 2 + gap
  );
  const clampTile = (x, y, item) => ({
    x: Math.max(bounds.x0 + item.width / 2, Math.min(bounds.x1 - item.width / 2, x)),
    y: Math.max(bounds.y0 + item.height / 2, Math.min(bounds.y1 - item.height / 2, y))
  });
  const remember = (item, point) => {
    placed.push({...item, ...point});
    output.set(item.id, point);
  };
  remember(selected, {x: cx, y: cy});
  const others = items.filter(item => item !== selected)
    .sort((a, b) => Number(b.related) - Number(a.related) ||
      b.width * b.height - a.width * a.height || a.id.localeCompare(b.id));
  for (const item of others) {
    const desired = clampTile(item.desiredX, item.desiredY, item);
    let best = null;
    if (!conflicts(desired.x, desired.y, item)) best = desired;
    // Search near the preferred position first. Every candidate has a full
    // marker-plus-label rectangle, so neither markers nor labels collide.
    for (let radius = 26; !best && radius < 3000; radius += 26) {
      const count = Math.max(12, Math.ceil(radius * Math.PI * 2 / 36));
      for (let k = 0; k < count; k++) {
        const angle = k / count * Math.PI * 2;
        const point = clampTile(desired.x + Math.cos(angle) * radius,
          desired.y + Math.sin(angle) * radius, item);
        if (!conflicts(point.x, point.y, item)) {best = point; break;}
      }
    }
    if (!best) throw new Error(`No collision-free position available for ${item.id}`);
    remember(item, best);
  }
  return output;
}

if (typeof module !== 'undefined' && module.exports) module.exports = {packPathwayTiles};

// Label rectangles must remain outside the clear connection disk. Marker
// positions stay on their rings; unlike bundle packing, labels cannot drift
// back over a spoke or its gene text. Reserve the maximum hover footprint.
function packExteriorLabels(items, selectedId, circle, bounds, obstacles, gap) {
  const placed=[];const result=new Map();
  const clamp=(x,y,item)=>({
    x:Math.max(bounds.x0+item.width/2,Math.min(bounds.x1-item.width/2,x)),
    y:Math.max(bounds.y0+item.height/2,Math.min(bounds.y1-item.height/2,y))
  });
  const intersects=(x,y,item,other,padding)=>
    Math.abs(x-other.x)<(item.width+other.width)/2+padding&&
    Math.abs(y-other.y)<(item.height+other.height)/2+padding;
  const clear=(point,item)=>{
    const dx=Math.max(Math.abs(point.x-circle.cx)-item.width/2,0);
    const dy=Math.max(Math.abs(point.y-circle.cy)-item.height/2,0);
    if(item.id!==selectedId&&Math.hypot(dx,dy)<circle.radius+48)return false;
    if(placed.some(other=>intersects(point.x,point.y,item,other,gap)))return false;
    if(obstacles.some(other=>intersects(point.x,point.y,item,other,14)))return false;
    // Keep every peripheral label on the outward side of its own marker.
    if(item.id!==selectedId&&
      (point.x-item.markerX)*item.ux+(point.y-item.markerY)*item.uy<18)return false;
    return true;
  };
  const ordered=[items.find(item=>item.id===selectedId),...items.filter(item=>item.id!==selectedId)
    .sort((a,b)=>Number(b.related)-Number(a.related)||b.width*b.height-a.width*a.height||a.id.localeCompare(b.id))];
  for(const item of ordered){
    let best=null;const ideal=clamp(item.desiredX,item.desiredY,item);
    if(clear(ideal,item))best=ideal;
    for(let radius=28;!best&&radius<5000;radius+=28){
      const count=Math.max(16,Math.ceil(radius*Math.PI*2/40));
      for(let k=0;k<count;k++){
        const angle=k/count*Math.PI*2;
        const point=clamp(ideal.x+Math.cos(angle)*radius,ideal.y+Math.sin(angle)*radius,item);
        if(clear(point,item)){best=point;break;}
      }
    }
    if(!best)throw new Error(`No exterior label position available for ${item.id}`);
    placed.push({...item,...best});result.set(item.id,best);
  }
  return result;
}
