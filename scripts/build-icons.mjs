import {writeFile} from 'node:fs/promises';
import {deflateSync} from 'node:zlib';
import {crc32} from '../preflight.mjs';
function color(x,y){
  const dx=Math.abs(x-20),dy=Math.abs(y-20);
  if(dx<=18&&dy<=18&&(dx<=13||dy<=13||(dx-13)**2+(dy-13)**2<=25)){
    if(x>=11&&x<=29&&y>=17&&y<=24)return [135,178,232];
    if(((Math.abs(x-8)<1.1||Math.abs(x-32)<1.1)&&(y>=8&&y<=14||y>=26&&y<=32))||
      ((Math.abs(y-8)<1.1||Math.abs(y-32)<1.1)&&(x>=8&&x<=14||x>=26&&x<=32)))return [179,210,243];
    if(y>=29&&y<=30.3&&x>=14&&x<=26)return [80,111,148];
    return [25,39,57];
  }
  return [14,18,27];
}
function chunk(type,payload){
  const len=Buffer.alloc(4),crc=Buffer.alloc(4),data=Buffer.concat([Buffer.from(type),payload]);
  len.writeUInt32BE(payload.length);crc.writeUInt32BE(crc32(data));return Buffer.concat([len,data,crc]);
}
for(const size of [192,512]){
  const raw=Buffer.alloc((3*size+1)*size);
  for(let y=0;y<size;y++)for(let x=0;x<size;x++)raw.set(color(x/size*56-8,y/size*56-8),y*(3*size+1)+1+x*3);
  const h=Buffer.alloc(13);h.writeUInt32BE(size);h.writeUInt32BE(size,4);h[8]=8;h[9]=2;
  await writeFile(new URL(`../assets/install-${size}.png`,import.meta.url),Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',h),chunk('IDAT',deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]));
}
