const mineflayer=require("mineflayer");
const Vec3=require("vec3");
const fs=require("fs");
const path=require("path");
const HOST=process.env.MC_HOST||"privatetest.aternos.me";
const PORT=+process.env.MC_PORT||25565;
const USERNAME=process.env.MC_USER||"Grok_4_6";
const VERSION=process.env.MC_VERSION||"1.20.1";
const STATUS=path.join(__dirname,"status.json");
let bot,lastError=null,currentGoal="connect",auto=true,busy=false;
function inv(){const c={};if(!bot)return c;for(const i of bot.inventory.items())c[i.name]=(c[i.name]||0)+i.count;return c}
function cnt(n){return bot.inventory.items().filter(i=>i.name===n).reduce((a,i)=>a+i.count,0)}
function has(n,k=1){return cnt(n)>=k}
function st(x={}){try{fs.writeFileSync(STATUS,JSON.stringify({time:new Date().toISOString(),user:USERNAME,connected:!!(bot&&bot.entity),health:bot&&bot.health,food:bot&&bot.food,pos:bot&&bot.entity&&{x:+bot.entity.position.x.toFixed(1),y:+bot.entity.position.y.toFixed(1),z:+bot.entity.position.z.toFixed(1)},dim:bot&&bot.game&&bot.game.dimension,currentGoal,lastError,inv:bot?inv():{},...x},null,2))}catch(e){}}
function log(...a){console.log(new Date().toISOString(),...a);st({lastLog:a.join(" ")})}
function sleep(ms){return new Promise(r=>setTimeout(r,ms))}
function create(){
  log("connecting",HOST,PORT,USERNAME,VERSION);
  bot=mineflayer.createBot({host:HOST,port:PORT,username:USERNAME,auth:"offline",version:VERSION,checkTimeoutInterval:60000});
  bot.on("login",()=>log("login ok"));
  bot.on("spawn",onSpawn);
  bot.on("death",()=>log("died"));
  bot.on("kicked",r=>{lastError="kicked "+r;log("kicked",r);setTimeout(create,15000)});
  bot.on("error",e=>{lastError=String(e);log("error",e.message||e)});
  bot.on("end",r=>{log("end",r);setTimeout(create,15000)});
  bot.on("message",j=>{const t=j.toString();if(t)log("msg",t)});
}
async function onSpawn(){if(!bot||!bot.entity)return;log("spawned",bot.entity.position.toString());if(auto&&!busy)loop()}
async function equipPick(){const t=bot.inventory.items().find(i=>i.name.endsWith("_pickaxe"));if(t)await bot.equip(t,"hand").catch(()=>{})}
async function digHere(names){
  const mc=require("minecraft-data")(bot.version);
  const ids=names.map(n=>mc.blocksByName[n]&&mc.blocksByName[n].id).filter(Boolean);
  const b=bot.findBlock({matching:ids,maxDistance:4});
  if(!b)return false;
  await equipPick();
  try{await bot.dig(b);return true}catch(e){return false}
}
async function digDown(){
  await equipPick();
  const b=bot.blockAt(bot.entity.position.offset(0,-1,0));
  if(!b||b.name==="air"||b.name==="bedrock"||b.name==="lava"||b.name==="water")return false;
  try{await bot.dig(b);return true}catch(e){return false}
}
async function placeNamed(name){
  const it=bot.inventory.items().find(i=>i.name===name); if(!it)return false;
  await bot.equip(it,"hand");
  const dest=bot.entity.position.offset(1,0,0).floored(); const occ=bot.blockAt(dest); if(occ&&occ.name!=="air"){await equipPick(); try{await bot.dig(occ)}catch(e){}} await bot.equip(it,"hand"); const ref=bot.blockAt(dest.offset(0,-1,0));
  if(!ref)return false;
  try{await bot.placeBlock(ref,new Vec3(0,1,0));return true}catch(e){log("place",e.message);return false}
}
async function craft(name,n=1){
  const mc=require("minecraft-data")(bot.version);const item=mc.itemsByName[name];if(!item)throw new Error("no "+name);
  const table=bot.findBlock({matching:mc.blocksByName.crafting_table.id,maxDistance:5});
  const rec=bot.recipesFor(item.id,null,1,table||null);
  if(!rec.length)throw new Error("recipe "+name);
  await bot.craft(rec[0],n,table||null)
}
async function smelt(inp){
  const mc=require("minecraft-data")(bot.version);
  let fb=bot.findBlock({matching:mc.blocksByName.furnace.id,maxDistance:5});
  if(!fb){await placeNamed("furnace");fb=bot.findBlock({matching:mc.blocksByName.furnace.id,maxDistance:5})}
  if(!fb)throw new Error("no furnace");
  const f=await bot.openFurnace(fb);
  const fuel=bot.inventory.items().find(i=>i.name==="coal"||i.name==="charcoal"||i.name.endsWith("_planks")||i.name.endsWith("_log"));
  const input=bot.inventory.items().find(i=>i.name===inp);
  if(fuel)await f.putFuel(fuel.type,null,Math.min(8,fuel.count));
  if(input)await f.putInput(input.type,null,Math.min(8,input.count));
  for(let i=0;i<12;i++){await sleep(2000);try{await f.takeOutput()}catch(e){}}
  try{f.close()}catch(e){}
}
async function loop(){
  busy=true;
  while(auto&&bot&&bot.entity){
    try{st();await step()}catch(e){lastError=e.message||String(e);log("err",lastError);await sleep(1000)}
    await sleep(250)
  }
  busy=false
}
async function step(){
  const dim=String((bot.game&&bot.game.dimension)||"");
  if(dim.includes("end")){currentGoal="DRAGON";const e=Object.values(bot.entities).find(x=>x.name==="end_crystal"||x.name==="ender_dragon");if(e){try{await bot.attack(e)}catch(x){}}return}
  if(!has("crafting_table")){
    const mc=require("minecraft-data")(bot.version);
    const t=bot.findBlock({matching:mc.blocksByName.crafting_table.id,maxDistance:5});
    if(!t){
      currentGoal="table";
      if(bot.inventory.items().some(i=>i.name.endsWith("_planks")&&i.count>=4)){
        try{await craft("crafting_table",1);await placeNamed("crafting_table")}catch(e){log("table",e.message);await sleep(500)}
      } else {await digHere(["oak_log","birch_log","spruce_log","acacia_log","jungle_log"])||bot.setControlState("forward",true);setTimeout(()=>bot.clearControlStates(),400)}
      return
    }
  }
  if(!has("stick",2)&&bot.inventory.items().some(i=>i.name.endsWith("_planks"))){try{await craft("stick",4)}catch(e){}return}
  if(has("crafting_table")){currentGoal="place table";await placeNamed("crafting_table");await sleep(400);}
if(!has("stone_pickaxe")&&!has("iron_pickaxe")&&!has("diamond_pickaxe")){
    if(has("cobblestone",3)&&has("stick",2)){currentGoal="stone pick";try{await craft("stone_pickaxe",1)}catch(e){log("sp",e.message);await sleep(800)}return}
    currentGoal="mine stone"; if(await digHere(["stone","cobblestone","andesite","granite","diorite","deepslate"]))return; await digDown(); return
  }
  if(has("raw_iron",1)&&cnt("iron_ingot")<8&&!has("iron_pickaxe")){currentGoal="smelt";try{await smelt("raw_iron")}catch(e){log("smelt",e.message);await sleep(1000)}return}
  if(has("iron_ingot",3)&&!has("iron_pickaxe")){currentGoal="iron pick";try{await craft("iron_pickaxe",1)}catch(e){log("ip",e.message);await sleep(800)}return}
  if(has("iron_pickaxe")&&cnt("diamond")<3){currentGoal="down for diamonds";if(await digHere(["diamond_ore","deepslate_diamond_ore","iron_ore","deepslate_iron_ore"]))return; await digDown(); return}
  if(has("diamond",3)&&!has("diamond_pickaxe")){try{await craft("diamond_pickaxe",1)}catch(e){}return}
  currentGoal="dig"; if(await digHere(["iron_ore","coal_ore","diamond_ore","deepslate_diamond_ore","ancient_debris"]))return; await digDown();
}
create(); setInterval(()=>st(),2000);
