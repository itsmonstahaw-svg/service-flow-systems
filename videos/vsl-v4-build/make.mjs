import fs from 'fs'; import {geoAlbersUsa, geoPath} from 'd3-geo'; import {feature} from 'topojson-client';
const us = JSON.parse(fs.readFileSync('node_modules/us-atlas/states-10m.json'));
const st = feature(us, us.objects.states);
const W=1240,H=760; const proj=geoAlbersUsa().fitSize([W,H], st); const p=geoPath(proj);
const out={W,H,states:{}};
for(const f of st.features){ const d=p(f); if(!d) continue; out.states[f.id]={d, c:p.centroid(f)}; }
fs.writeFileSync('../usmap.json', JSON.stringify(out));
console.log(Object.keys(out.states).length);
