const mineflayer=require("mineflayer");
const Vec3=require("vec3");
const fs=require("fs");
const path=require("path");
const HOST=process.env.MC_HOST||"privatetest.aternos.me";
const PORT=+process.env.MC_PORT||25565;
const USERNAME=process.env.MC_USER||"Grok_4_6";
const VERSION=process.env.MC_VERSION||"1.20.1";
const STATUS=path.join(__dirname,"status.json");
let bot,lastError=null,currentGoal="connect",auto=true;
function inv(){const c={};if(!bot)return c;for(const i of bot.inventory.items())c[i.name]=(c[i.name]||0)+i.count;return c}
function cnt(n){return bot.inventory.items().filter(i=>i.name===n).reduce((a,i)=>a+i.count,0)}
function has(n,k=1){return cnt(n)>=k}
function st(x={}){try{fs.writeFileSync(STATUS,JSON.stringify({time:new Date().toISOString(),user:USERNAME,connected:!!(bot&&bot.entity),health:bot&&bot.health,food:bot&&bot.food,pos:bot&&bot.entity&&{x:bot.entity.position.x,y:bot.entity.position.y,z:bot.entity.position.z},dim:bot&&bot.game&&bot.game.dimension,currentGoal,auto,lastError,inv:bot?inv():{},...x},null,2))}catch(e){}}
function log(...a){console.log(new Date().toISOString(),...a);st({lastLog:a.join(" ")})}
function sleep(ms){return new Promise(r=>setTimeout(r,ms))}
function create(){
  log("connecting",HOST,PORT,USERNAME,VERSION);
  bot=mineflayer.createBot({host:HOST,port:PORT,username:USERNAME,auth:"offline",version:VERSION,checkTimeoutInterval:60000});
  bot.on("login",()=>log("login ok"));
  bot.on("spawn",onSpawn);
  bot.on("death",()=>log("died"));
  bot.on("kicked",r=>{lastError="kicked "+r;log("kicked",r);setTimeout(create,8000)});
  bot.on("error",e=>{lastError=String(e);log("error",e.message||e)});
  bot.on("end",r=>{log("end",r);setTimeout(create,8000)});
  bot.on("message",j=>{const t=j.toString();if(t)log("msg",t)});
}
async function onSpawn(){log("spawned",bot.entity.position);st();if(auto)loop().catch(e=>{lastError=String(e);log("loop",e)})}
async function lookDig(names){
  const mc=require("minecraft-data")(bot.version);
  const ids=names.map(n=>mc.blocksByName[n]&&mc.blocksByName[n].id).filter(Boolean);
  const b=bot.findBlock({matching:ids,maxDistance:4});
  if(!b)return false;
  const tool=bot.inventory.items().find(i=>i.name.endsWith("_pickaxe")||i.name.endsWith("_axe")||i.name.endsWith("_sword"));
  if(tool)await bot.equip(tool,"hand").catch(()=>{});
  try{await bot.dig(b);return true}catch(e){return false}
}
function walk(ms){bot.setControlState("forward",true);bot.setControlState("jump",true);setTimeout(()=>{bot.clearControlStates()},ms)}
async function craft(name,n=1){
  const mc=require("minecraft-data")(bot.version);const item=mc.itemsByName[name];if(!item)throw new Error("no "+name);
  let table=bot.findBlock({matching:mc.blocksByName.crafting_table.id,maxDistance:6});
  let rec=bot.recipesFor(item.id,null,1,table||null);
  if(!rec.length)throw new Error("recipe "+name);
  await bot.craft(rec[0],n,table||null)
}
async function smelt(inp){
  const mc=require("minecraft-data")(bot.version);
  let fb=bot.findBlock({matching:mc.blocksByName.furnace.id,maxDistance:6});
  if(!fb&&has("furnace")){const it=bot.inventory.items().find(i=>i.name==="furnace");await bot.equip(it,"hand");const ref=bot.blockAt(bot.entity.position.offset(0,-1,1));try{await bot.placeBlock(ref,new Vec3(0,1,0))}catch(e){}fb=bot.findBlock({matching:mc.blocksByName.furnace.id,maxDistance:6})}
  if(!fb)throw new Error("no furnace");
  const f=await bot.openFurnace(fb);
  const fuel=bot.inventory.items().find(i=>i.name==="coal"||i.name==="charcoal"||i.name.endsWith("_planks")||i.name.endsWith("_log"));
  const input=bot.inventory.items().find(i=>i.name===inp);
  if(fuel)await f.putFuel(fuel.type,null,Math.min(8,fuel.count));
  if(input)await f.putInput(input.type,null,Math.min(8,input.count));
  await sleep(20000);
  try{await f.takeOutput()}catch(e){}
  try{f.close()}catch(e){}
}
async function loop(){while(auto&&bot&&bot.entity){try{st();await progress()}catch(e){lastError=e.message||String(e);log("err",lastError);await sleep(800)}await sleep(150)}}
async function progress(){
  if(bot.game.dimension&&String(bot.game.dimension).includes("end")){currentGoal="DRAGON";const cr=Object.values(bot.entities).find(e=>e.name==="end_crystal");if(cr){try{await bot.attack(cr)}catch(e){}}const dr=Object.values(bot.entities).find(e=>e.name==="ender_dragon");if(dr){try{await bot.attack(dr)}catch(e){}}return}
  if(!has("wooden_pickaxe")&&!has("stone_pickaxe")&&!has("iron_pickaxe")){currentGoal="wood";if(await lookDig(["oak_log","birch_log","spruce_log","jungle_log","acacia_log","dark_oak_log"]))return;walk(800);return}
  if(cnt("cobblestone")<8&&!has("stone_pickaxe")){currentGoal="stone";if(await lookDig(["stone","cobblestone","andesite","diorite","granite","deepslate"]))return;walk(400);return}
  if(has("cobblestone",3)&&has("stick",2)&&!has("stone_pickaxe")&&!has("iron_pickaxe")){try{await craft("stone_pickaxe",1)}catch(e){log("st",e.message)}return}
  if(has("raw_iron",3)&&cnt("iron_ingot")<8&&!has("iron_pickaxe")){currentGoal="smelt";try{await smelt("raw_iron")}catch(e){log("smelt",e.message);walk(600)}return}
  if(has("iron_ingot",3)&&!has("iron_pickaxe")){try{await craft("iron_pickaxe",1)}catch(e){log("ip",e.message)}return}
  if(has("iron_pickaxe")&&!has("diamond",3)){currentGoal="diamonds";if(await lookDig(["diamond_ore","deepslate_diamond_ore","iron_ore","deepslate_iron_ore","deepslate","stone"]))return;bot.setControlState("sneak",false);walk(500);return}
  if(has("diamond",3)&&!has("diamond_pickaxe")){try{await craft("diamond_pickaxe",1)}catch(e){}return}
  currentGoal="explore";if(await lookDig(["iron_ore","deepslate_iron_ore","coal_ore","diamond_ore","deepslate_diamond_ore","ancient_debris"]))return;walk(700);
}
create();setInterval(()=>st(),2000);
