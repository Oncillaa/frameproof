import {test} from 'node:test';
import assert from 'node:assert/strict';
import {deflateSync} from 'node:zlib';
import {LIMITS,inspectFile,matchDecoded,checkDimensions,crc32} from '../preflight.mjs';
import {pointAt,checkedCover,rectFromDrag,labelText,makeShape,historyPush,renderOrder,arrowGeometry,safeName,COVER_COLOR} from '../core.mjs';

const size={width:128,height:96};
const style={color:'blue',stroke:4,font:18,text:'Note'};
function png(w,h,extra=[]){
 const chunk=(tag,body)=>{const a=Buffer.alloc(4),b=Buffer.alloc(4),data=Buffer.concat([Buffer.from(tag),body]);a.writeUInt32BE(body.length);b.writeUInt32BE(crc32(data));return Buffer.concat([a,data,b]);};
 const header=Buffer.alloc(13);header.writeUInt32BE(w);header.writeUInt32BE(h,4);header[8]=8;header[9]=6;
 return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',header),...extra.map(([a,b])=>chunk(a,b)),chunk('IDAT',deflateSync(Buffer.alloc(10))),chunk('IEND',Buffer.alloc(0))]);
}
function jpeg(w,h,marker=0xc0){
 const head=Buffer.from([255,216,255,marker,0,17,8,h>>8,h&255,w>>8,w&255,3,1,17,0,2,17,1,3,17,1]);
 return Buffer.concat([head,Buffer.from([255,218,0,12,3,1,0,2,0,3,0,0,63,0,0,255,217])]);
}
function riff(chunks){
 const parts=chunks.map(([tag,bytes])=>{const n=Buffer.alloc(4);n.writeUInt32LE(bytes.length);return Buffer.concat([Buffer.from(tag),n,bytes,Buffer.alloc(bytes.length&1)]);});
 const n=Buffer.alloc(4);n.writeUInt32LE(4+parts.reduce((sum,p)=>sum+p.length,0));
 return Buffer.concat([Buffer.from('RIFF'),n,Buffer.from('WEBP'),...parts]);
}
function vp8l(w,h){const data=Buffer.alloc(5);data[0]=0x2f;data.writeUInt32LE(((h-1)<<14)|(w-1),1);return data;}

test('PNG header geometry, CRC, source size and APNG checks',()=>{
 assert.deepEqual(inspectFile(png(7,5)),{format:'PNG',mime:'image/png',width:7,height:5});
 assert.throws(()=>inspectFile(png(4096,4096)),/pixels/);
 assert.throws(()=>inspectFile(png(5000,1)),/dimensions/);
 assert.throws(()=>inspectFile(png(4,4,[['acTL',Buffer.alloc(8)]])),/Animated/);
 const broken=png(4,4);broken[19]^=1;assert.throws(()=>inspectFile(broken),/checksum/);
 assert.throws(()=>inspectFile(png(4,4).subarray(0,-1)),/truncated/);
});
test('JPEG marker parser reads baseline and progressive dimensions, rejects invalid lengths and oversized headers',()=>{
 assert.deepEqual(inspectFile(jpeg(240,128)),{format:'JPEG',mime:'image/jpeg',width:240,height:128});
 assert.equal(inspectFile(jpeg(180,120,0xc2)).height,120);
 assert.throws(()=>inspectFile(jpeg(5,5,0xc3)),/Unsupported/);
 assert.throws(()=>inspectFile(jpeg(5000,5)),/dimensions/);
 assert.throws(()=>inspectFile(jpeg(5,5).subarray(0,-1)),/Incomplete/);
});
test('WebP lossless and lossy frame headers, extended dimensions, animations',()=>{
 assert.deepEqual(inspectFile(riff([['VP8L',vp8l(64,31)]])),{format:'WebP',mime:'image/webp',width:64,height:31});
 const lossy=Buffer.from([0,0,0,157,1,42,128,0,64,0]);assert.equal(inspectFile(riff([['VP8 ',lossy]])).width,128);
 const ext=Buffer.alloc(10);ext[4]=63;ext[7]=30;
 assert.equal(inspectFile(riff([['VP8X',ext],['VP8L',vp8l(64,31)]])).height,31);
 ext[0]=2;assert.throws(()=>inspectFile(riff([['VP8X',ext],['VP8L',vp8l(64,31)]])),/Animated/);
 ext[0]=0;assert.throws(()=>inspectFile(riff([['VP8X',ext],['VP8L',vp8l(3,3)]])),/Malformed/);
 assert.throws(()=>inspectFile(riff([['VP8L',vp8l(5000,1)]])),/dimensions/);
});
test('rejects spoofed input and large compressed bytes before decoding',()=>{
 assert.throws(()=>inspectFile(Buffer.from('not an image, at all')),/Choose a static/);
 assert.throws(()=>inspectFile(Buffer.alloc(LIMITS.fileBytes+1)),/exceeds/);
});
test('decoded dimensions allow only correct normal or transposed orientation',()=>{
 assert.doesNotThrow(()=>matchDecoded({width:8,height:4},4,8));
 assert.throws(()=>matchDecoded({width:8,height:4},4,4),/do not match/);
 assert.throws(()=>checkDimensions(4096,4096),/pixels/);
});
test('zoom mapping is independent of CSS canvas size and clamps edges',()=>{
 const bounds={left:10,top:60,width:256,height:192};
 assert.deepEqual(pointAt(bounds,size,138,156),{x:64,y:48});
 assert.deepEqual(pointAt(bounds,size,-1,1000),{x:0,y:96});
 assert.throws(()=>pointAt({...bounds,width:0},size,0,0));
});
test('cover coordinates must be integral and wholly inside the actual image',()=>{
 assert.deepEqual(checkedCover({x:20,y:15,width:40,height:25},size),{type:'cover',x:20,y:15,width:40,height:25});
 for(const r of [{x:-1,y:0,width:1,height:1},{x:0.1,y:0,width:2,height:2},{x:0,y:0,width:0,height:1},{x:127,y:95,width:2,height:1},{x:0,y:0,width:Infinity,height:1}])assert.throws(()=>checkedCover(r,size),/whole pixel/);
 assert.deepEqual(checkedCover({x:127,y:95,width:1,height:1},size),{type:'cover',x:127,y:95,width:1,height:1});
});
test('cover drags round outward in both directions and clamp to image bounds',()=>{
 assert.deepEqual(rectFromDrag({x:10.1,y:11.2},{x:20.9,y:30.3},size),{x:10,y:11,width:11,height:20});
 assert.deepEqual(rectFromDrag({x:129,y:110},{x:120.5,y:80.1},size),{x:120,y:80,width:8,height:16});
 assert.throws(()=>rectFromDrag({x:2,y:2},{x:2,y:10},size),/Drag a visible/);
});
test('arrows and rectangles validate relevant style and label ignores unused stroke',()=>{
 const rect=makeShape('rect',{x:3,y:7},{x:25,y:20},size,{...style,font:NaN});
 assert.equal(rect.width,22);assert.equal(rect.color,'#65aaf4');
 const arrow=makeShape('arrow',{x:0,y:0},{x:10,y:10},size,style);assert.equal(arrow.x2,10);assert.ok(arrowGeometry(arrow).left.x<10);
 const text=makeShape('label',{x:128,y:96},{x:128,y:96},size,{...style,stroke:NaN,text:'<literal>'});assert.equal(text.text,'<literal>');assert.equal(text.x,127);
 assert.throws(()=>makeShape('arrow',{x:1,y:1},{x:1,y:1},size,style),/visible arrow/);
});
test('cover ignores style and is always an opaque final layer',()=>{
 const cover=makeShape('cover',{x:0,y:0},{x:4,y:5},size,{color:'invalid'});
 assert.deepEqual(cover,{type:'cover',x:0,y:0,width:4,height:5});
 assert.equal(COVER_COLOR,'#11151c');
 const ordered=renderOrder([{type:'cover',id:1},{type:'arrow',id:2},{type:'cover',id:3},{type:'label',id:4}]);
 assert.deepEqual(ordered.map(m=>m.id),[2,4,1,3]);
});
test('history bounded and immutable snapshots',()=>{
 const mark={type:'cover',x:10};let h=[];
 for(let i=0;i<60;i++)h=historyPush(h,[mark]);
 assert.equal(h.length,LIMITS.history);mark.x=20;assert.equal(h[0][0].x,10);
});
test('label and filename text bounded, source paths not preserved',()=>{
 assert.equal(labelText('   a <b>\n 🙂 '),'a <b>  🙂');
 assert.equal(Array.from(labelText('🙂'.repeat(100))).length,LIMITS.text);
 assert.throws(()=>labelText(' \n '),/Enter label/);
 assert.equal(safeName('a/b\\c\u202ed.png'),'a_b_cd.png');
});
