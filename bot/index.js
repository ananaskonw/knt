const mineflayer=require("mineflayer");
const {pathfinder,Movements,goals}=require("mineflayer-pathfinder");
const collectBlock=require("mineflayer-collectblock").plugin;
const pvp=require("mineflayer-pvp").plugin;
const Vec3=require("vec3");
const fs=require("fs");
const path=require("path");
const readline=require("readline");
const HOST=process.env.MC_HOST||"privatetest.aternos.me";
const PORT=+process.env.MC_PORT||25565;
const USERNAME=process.env.MC_USER||"Grok_4_6";
const VERSION=process.env.MC_VERSION||"1.20.1";
const STATUS=path.join(__dirname,"status.json");
let bot,lastError=null,currentGoal="connect",auto=true;
function inv(){const c={};if(!bot)return c;for(const i of bot.inventory.items())c[i.name]=(c[i.name]||0)+i.count;return c}
function cnt(n){return bot.inventory.items().filter(i=>i.name===n).reduce((a,i)=>a+i.count,0)}
function has(n,k=1){return cnt(n)>=k}
function st(x={}){fs.writeFileSync(STATUS,JSON.stringify({time:new Date().toISOString(),user:USERNAME,connected:!!(bot&&bot.entity),health:bot&&bot.health,food:bot&&bot.food,pos:bot&&bot.entity&&bot.entity.position,dim:bot&&bot.game&&bot.game.dimension,currentGoal,auto,lastError,inv:bot?inv():{},players:bot?Object.keys(bot.players):[],...x},null,2))}
function log(...a){console.log(new Date().toISOString(),...a);st({lastLog:a.join(" ")})}
function sleep(ms){return new Promise(r=>setTimeout(r,ms))}
function create(){
  log("connecting",HOST,PORT,USERNAME,VERSION);
  bot=mineflayer.createBot({host:HOST,port:PORT,username:USERNAME,auth:"offline",version:VERSION});
  bot.loadPlugin(pathfinder);bot.loadPlugin(collectBlock);bot.loadPlugin(pvp);
  bot.on("login",()=>log("login ok"));
  bot.on("spawn",onSpawn);
  bot.on("death",()=>{log("died");currentGoal="respawn"});
  bot.on("kicked",r=>{lastError="kicked "+r;log("kicked",r);setTimeout(create,8000)});
  bot.on("error",e=>{lastError=String(e);log("error",e.message||e)});
  bot.on("end",r=>{log("end",r);setTimeout(create,8000)});
  bot.on("chat",(u,m)=>log("chat",u+":",m));
  bot.on("message",j=>{const t=j.toString();if(t)log("msg",t)});
}
async function onSpawn(){
  log("spawned",bot.entity.position);
  const mcData=require("minecraft-data")(bot.version);
  const mv=new Movements(bot,mcData);mv.canDig=true;bot.pathfinder.setMovements(mv);
  st();
  if(auto)loop().catch(e=>{lastError=String(e);log("loop",e)});
}
async function go(p,r=2){currentGoal="goto "+p;await bot.pathfinder.goto(new goals.GoalNear(p.x,p.y,p.z,r))}
async function digNear(names){
  const mc=require("minecraft-data")(bot.version);
  const ids=names.map(n=>mc.blocksByName[n]&&mc.blocksByName[n].id).filter(Boolean);
  const b=bot.findBlock({matching:ids,maxDistance:5});
  if(!b)return false;
  const tool=bot.inventory.items().find(i=>i.name.endsWith("_pickaxe")||i.name.endsWith("_axe"));
  if(tool)await bot.equip(tool,"hand").catch(()=>{});
  try{await bot.dig(b);return true}catch(e){log("dig",e.message);return false}
}
async function collect(names,amt){
  let got=0;
  while(got<amt){
    if(await digNear(names)){got++;st();continue}
    const mc=require("minecraft-data")(bot.version);
    let block=null;
    for(const n of names){const b=mc.blocksByName[n];if(!b)continue;block=bot.findBlock({matching:b.id,maxDistance:32});if(block)break}
    if(!block){log("none",names.join(","));return got}
    try{await bot.collectBlock.collect(block);got++;st()}catch(e){log("collect",e.message);await sleep(200);got++}
  }return got
}
async function craft(name,n=1){
  const mc=require("minecraft-data")(bot.version);const item=mc.itemsByName[name];if(!item)throw new Error("no "+name);
  let rec=bot.recipesFor(item.id,null,1,null);
  let table=null;
  if(!rec.length){table=bot.findBlock({matching:mc.blocksByName.crafting_table.id,maxDistance:32});rec=bot.recipesFor(item.id,null,1,table);if(!rec.length)throw new Error("recipe "+name);if(table)await go(table.position,3)}
  await bot.craft(rec[0],n,table)
}
async function smeltAll(inp){
  const mc=require("minecraft-data")(bot.version);
  let fb=bot.findBlock({matching:mc.blocksByName.furnace.id,maxDistance:16});
  if(!fb&&has("furnace")){const it=bot.inventory.items().find(i=>i.name==="furnace");await bot.equip(it,"hand");const ref=bot.blockAt(bot.entity.position.offset(0,-1,1));try{await bot.placeBlock(ref,new Vec3(0,1,0))}catch(e){log("pf",e.message)}fb=bot.findBlock({matching:mc.blocksByName.furnace.id,maxDistance:8})}
  if(!fb)throw new Error("no furnace");
  await go(fb.position,3);
  const f=await bot.openFurnace(fb);
  const fuel=bot.inventory.items().find(i=>i.name==="coal"||i.name==="charcoal"||i.name.endsWith("_log")||i.name.endsWith("_planks"));
  const input=bot.inventory.items().find(i=>i.name===inp);
  if(fuel)await f.putFuel(fuel.type,null,Math.min(fuel.count,8));
  if(input)await f.putInput(input.type,null,input.count);
  await sleep(15000);
  try{await f.takeOutput()}catch(e){}
  f.close();
}
async function placeTable(){
  if(!has("crafting_table"))return;
  const item=bot.inventory.items().find(i=>i.name==="crafting_table");
  await bot.equip(item,"hand");
  const ref=bot.blockAt(bot.entity.position.offset(1,-1,0));
  if(ref){try{await bot.placeBlock(ref,new Vec3(0,1,0))}catch(e){log("place",e.message)}}
}
async function equipBest(){for(const t of ["netherite","diamond","iron","stone","golden","wooden"]){const s=bot.inventory.items().find(i=>i.name===t+"_sword"||i.name===t+"_pickaxe");if(s){await bot.equip(s,"hand").catch(()=>{});break}}}
async function eat(){if(bot.food>=18)return;const f=bot.inventory.items().find(i=>/bread|cooked|apple|beef|pork|chicken/.test(i.name));if(!f)return;try{await bot.equip(f,"hand");await bot.consume()}catch(e){}}
async function fight(){const hs=["zombie","skeleton","creeper","spider","enderman","blaze","piglin","witch","drowned"];const e=Object.values(bot.entities).find(ent=>ent.type==="mob"&&hs.some(h=>ent.name&&ent.name.includes(h))&&ent.position.distanceTo(bot.entity.position)<8);if(e){await equipBest();bot.pvp.attack(e);await sleep(1200);bot.pvp.stop()}}
async function loop(){while(auto&&bot&&bot.entity){try{st();await eat();await fight();await progress()}catch(e){lastError=e.message||String(e);log("err",lastError);await sleep(1500)}await sleep(200)}}
async function progress(){
  await placeTable();
  if(!has("oak_log",6)&&!has("crafting_table")&&!bot.inventory.items().some(i=>i.name.endsWith("_planks")&&i.count>=4)&&!has("wooden_pickaxe")&&!has("stone_pickaxe")){currentGoal="wood";await collect(["oak_log","birch_log","spruce_log","jungle_log","acacia_log","dark_oak_log","mangrove_log","cherry_log"],8);return}
  const logs=bot.inventory.items().filter(i=>i.name.endsWith("_log"));
  if(logs.length&&!has("crafting_table")&&!has("wooden_pickaxe")){try{await craft(logs[0].name.replace("_log","_planks"),4)}catch(e){log("planks",e.message)}return}
  if(!has("crafting_table")&&bot.inventory.items().some(i=>i.name.endsWith("_planks")&&i.count>=4)&&!has("wooden_pickaxe")&&!has("stone_pickaxe")){try{await craft("crafting_table",1);await placeTable()}catch(e){log("table",e.message)}return}
  if(!has("stick",4)&&bot.inventory.items().some(i=>i.name.endsWith("_planks"))){try{await craft("stick",4)}catch(e){}return}
  if(!has("wooden_pickaxe")&&!has("stone_pickaxe")&&!has("iron_pickaxe")&&!has("diamond_pickaxe")){try{await craft("wooden_pickaxe",1)}catch(e){log("wp",e.message)}return}
  if(cnt("cobblestone")+cnt("cobbled_deepslate")<12&&!has("stone_pickaxe")&&!has("iron_pickaxe")){currentGoal="stone";await collect(["stone","cobblestone","deepslate","cobbled_deepslate","andesite","diorite","granite"],12);return}
  if(!has("stone_pickaxe")&&!has("iron_pickaxe")&&!has("diamond_pickaxe")&&has("cobblestone",3)&&has("stick",2)){try{await craft("stone_pickaxe",1);await craft("stone_sword",1).catch(()=>{});await craft("furnace",1).catch(()=>{})}catch(e){log("st",e.message)}return}
  if(cnt("raw_iron")+cnt("iron_ingot")<12&&!has("iron_pickaxe")){currentGoal="iron";const n=await collect(["iron_ore","deepslate_iron_ore"],8);if(!n){const d=bot.entity.position.offset((Math.random()-.5)*20,-2,(Math.random()-.5)*20);try{await go(d,3)}catch(e){}}return}
    if(has("raw_iron",3)&&!has("iron_ingot",3)&&!has("iron_pickaxe")){currentGoal="smelt";try{await smeltAll("raw_iron")}catch(e){log("smelt",e.message)}return}
if(has("iron_ingot",3)&&!has("iron_pickaxe")&&!has("diamond_pickaxe")){try{await craft("iron_pickaxe",1)}catch(e){log("ip",e.message)}return}
  if(!has("diamond",3)&&!has("diamond_pickaxe")&&has("iron_pickaxe")){currentGoal="diamonds";if(bot.entity.position.y>-50){const d=bot.entity.position.clone();d.y=-58;try{await go(d,4)}catch(e){log("down",e.message)}}const n=await collect(["diamond_ore","deepslate_diamond_ore"],3);if(!n){const d=bot.entity.position.offset((Math.random()-.5)*20,0,(Math.random()-.5)*20);d.y=-58;try{await go(d,3)}catch(e){}}return}
  if(has("diamond",3)&&!has("diamond_pickaxe")){try{await craft("diamond_pickaxe",1)}catch(e){}return}
  if(bot.game.dimension==="minecraft:the_nether"||bot.game.dimension==="the_nether"){currentGoal="nether";const blaze=Object.values(bot.entities).find(e=>e.name==="blaze");if(blaze){await equipBest();bot.pvp.attack(blaze);await sleep(3000);bot.pvp.stop()}else{try{await go(bot.entity.position.offset((Math.random()-.5)*16,0,(Math.random()-.5)*16),3)}catch(e){}}return}
  if(bot.game.dimension==="minecraft:the_end"||bot.game.dimension==="the_end"){currentGoal="DRAGON";const cr=Object.values(bot.entities).filter(e=>e.name==="end_crystal");if(cr[0]){try{await go(cr[0].position,4);await bot.attack(cr[0])}catch(e){}return}const dr=Object.values(bot.entities).find(e=>e.name==="ender_dragon");if(dr){await equipBest();bot.pvp.attack(dr);await sleep(2000);bot.pvp.stop();return}try{await go(new Vec3(0,70,0),5)}catch(e){}return}
  if(has("ender_eye",12)){currentGoal="stronghold";try{const eye=bot.inventory.items().find(i=>i.name==="ender_eye");await bot.equip(eye,"hand");bot.activateItem();await sleep(2000);bot.deactivateItem()}catch(e){}try{await go(bot.entity.position.offset(Math.sin(bot.entity.yaw)*40,0,Math.cos(bot.entity.yaw)*40),4)}catch(e){}return}
  currentGoal="explore";try{await go(bot.entity.position.offset((Math.random()-.5)*20,-1,(Math.random()-.5)*20),4)}catch(e){}
}
const rl=readline.createInterface({input:process.stdin,output:process.stdout});
rl.on("line",async l=>{const p=l.trim().split(/\s+/);const c=p[0];if(!c)return;log("cmd",l);if(c==="status"){st();console.log(fs.readFileSync(STATUS,"utf8"))}else if(c==="say")bot.chat(p.slice(1).join(" "));else if(c==="stop"){auto=false;bot.pathfinder.setGoal(null);bot.pvp.stop()}else if(c==="auto"){auto=true;loop().catch(()=>{})}else if(c==="inv")console.log(inv())});
create();setInterval(()=>st(),2000);
