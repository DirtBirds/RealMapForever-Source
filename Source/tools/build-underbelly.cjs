// Design a standalone canal material for Dalaran, in the north-up map frame.
// stdin is a 1024 x 1024 row-major field of normalized blank coverage bytes
// for chart rectangle (320,112)..(992,640). Supply only white void statistics
// from registered, visible tiles. No client color samples are used as inks.
// Output is a bottom-origin, uncompressed BGRA TGA for the floor plan layer.
'use strict';
const fs = require('node:fs');
const n = 1024, count = n*n, voids = fs.readFileSync(0);
if (voids.length !== count || !process.argv[2]) throw Error('Expected blank coverage on stdin and TGA path');
const dst = Buffer.alloc(18 + count*4);
dst[2]=2;dst.writeUInt16LE(n,12);dst.writeUInt16LE(n,14);dst[16]=32;dst[17]=8;
const {sin,cos,exp,min,max,abs,floor} = Math;
const clamp = x => max(0,min(1,x));
function rand(x,y) {
    let t=Math.imul(x,112901279)^Math.imul(y,153099667);
    t=Math.imul(t^(t>>>16),0x7feb352d);
    t=Math.imul(t^(t>>>15),0x846ca68b);
    return ((t^(t>>>16))>>>0)/4294967296;
}
function noise(x,y) {
    const i=floor(x),j=floor(y);
    let a=x-i,b=y-j;
    a*=a*(3-2*a);b*=b*(3-2*b);
    return (rand(i,j)*(1-a)+rand(i+1,j)*a)*(1-b)+(rand(i,j+1)*(1-a)+rand(i+1,j+1)*a)*b;
}
// A short falloff keeps the white edge out of the filtered and nearest passes.
// Approximate distance to a bank also controls the depth shading.
const dist = Float32Array.from(voids,c=>c<150?0:32);
for(const s of [1,-1]) {
    for(let p=s>0?n+1:count-n-2;p>n&&p<count-n-1;p+=s) {
        dist[p]=min(dist[p],dist[p-s]+1,dist[p-n*s]+1,dist[p-n*s-s]+1.41,dist[p-n*s+s]+1.41);
    }
}
let filled=0;
for(let j=0;j<n;j++) for(let i=0;i<n;i++){
    const p=j*n+i, offset=18+4*((n-1-j)*n+i);
    const alpha=clamp((voids[p]/255-.055)*4.6);
    if(!alpha) continue;
    filled++;
    const x=320+(i+.5)*672/n,y=112+(j+.5)*528/n;
    const u=x*.965926+y*.258819, v=y*.965926-x*.258819;
    const m=noise(u*.036,v*.047), a=noise(u*.078,v*.28);
    const swell=v+3.3*m+1.6*a+1.4*sin(.085*u-.049*v);
    const ripples=noise(u*.124,swell*1.17);
    const shade=1-exp(-dist[p]*.15);
    const glint=clamp((ripples-.68)*3.5)*clamp((a-.45)*3.9);
    const light=(m-.5)*15+(a-.5)*9+(ripples-.5)*9+(rand(i,j)-.5)*6+glint*14;
    dst[offset  ]=max(12,Math.round(37+23*shade+light));
    dst[offset+1]=max(12,Math.round(39+25*shade+light));
    dst[offset+2]=max(10,Math.round(24+ 8*shade+light*.82));
    dst[offset+3]=Math.round(255*alpha);
}
if(filled<95000 || filled>215000) throw Error('Recheck the measured blank area');
fs.writeFileSync(process.argv[2],dst);
console.log(filled+' channel samples');
