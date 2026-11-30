# API digest: Blockbuster, Aperture, Metamorph, McLib, Minema (Minecraft 1.12.2)

Written for developers extending the Forge 1.12.2 mod "MCP Bridge". Everything below was read from the cloned sources unless it is marked **(inferred)**. Names are MCP names as they appear in the sources.

## 0. Checkouts, conventions, cross-check

### 0.1 Versions and commits

| Repo | Branch | Version in `gradle.properties` / `build.gradle` | Commit | `git describe` |
|---|---|---|---|---|
| `mchorse/blockbuster` | `1.12` | 2.7.2 (needs mclib 2.4.3, metamorph 1.4, aperture 1.8.2, minema 3.7) | `192480142b9eef0805014d32ac526f9027dc66f7` (2025-12-06) | `2.7.1-7-g19248014` |
| `mchorse/aperture` | `1.12` | 1.8.3 (needs mclib 2.4.2, minema 3.7) | `d8d627f928e7e676837205b9fd7ac72513e92f3c` (2024-08-08) | `1.8.2-2-gd8d627f` |
| `mchorse/metamorph` | `1.12` | 1.4 (needs mclib 2.4.2) | `d63b53edb2d959cad76eed5b64ecfe86667e4635` (2024-06-07) | `1.4` |
| `mchorse/mclib` | `1.12` | 2.4.3 | `e3f03025e95cefd974edf3c9864059ab12eac4b9` (2024-07-12) | `2.4.3-1-ge3f0302` |
| `daipenger/minema` | `1.12.2` | 3.7.1 (`build.gradle`) | `5134bafee767ffd1c37f707b2ea8fde1cadeec2c` (2022-07-19) | `v3.7.1-ShaderSync` |

Branch heads are slightly newer than the last git tags. The differences are small and listed so that code can stay compatible with the tagged releases:

- Blockbuster `2.7.1..HEAD` (10 files): `recording/actions/CommandAction.java` (player actors are temporarily opped while their command runs), `blockbuster_pack/morphs/SequencerMorph.java` (new NBT key `IgnoreAnimationLengthUI`), `blockbuster_pack/trackers/MorphTracker.java`, GUI files, `gradle.properties`.
- Aperture `1.8.2..HEAD` (2 files): `client/gui/GuiMinemaPanel.java`, `gradle.properties`.

### 0.2 Path prefixes used in this file

| Prefix | Directory |
|---|---|
| `BB/` | `/tmp/deps-src/blockbuster/src/main/java/mchorse/blockbuster/` |
| `BBP/` | `/tmp/deps-src/blockbuster/src/main/java/mchorse/blockbuster_pack/` |
| `AP/` | `/tmp/deps-src/aperture/src/main/java/mchorse/aperture/` |
| `MM/` | `/tmp/deps-src/metamorph/src/main/java/mchorse/metamorph/` |
| `VP/` | `/tmp/deps-src/metamorph/src/main/java/mchorse/vanilla_pack/` |
| `ML/` | `/tmp/deps-src/mclib/src/main/java/mchorse/mclib/` |
| `MN/` | `/tmp/deps-src/minema/src/main/java/info/ata4/minecraft/minema/` |

`File.java:123` means line 123 of that file at the commits above. Appendices A to D at the end of this file are machine-extracted from the same sources (outlines with line numbers, and the verbatim bodies of the NBT / JSON methods); use them as the reference for exact signatures.

### 0.3 Sides and threads (applies everywhere)

- **Server thread** (`MinecraftServer.addScheduledTask` / `callFromMainThread`, MCP Bridge `Ctx.main`): `mchorse.blockbuster.CommonProxy.manager`, `CommonProxy.scenes`, `CommonProxy.damage`, every `World`/entity/tile entity mutation, `mchorse.aperture.camera.CameraUtils` file helpers, `CameraAPI.playCameraProfile`.
- **Client thread** (`Minecraft.addScheduledTask`, MCP Bridge `MinemaTools.clientCall`): everything in `mchorse.aperture.ClientProxy` (`runner`, `control`, `cameraEditor`), `mchorse.blockbuster.ClientProxy` (`manager` is a *separate client-side* `RecordManager`), all of Minema (`@SideOnly(Side.CLIENT)` mod, `clientSideOnly = true`), skins and the file tree.
- In single player both threads live in one JVM, so MCP Bridge can call both sides directly, each on its own thread. On a dedicated server only the server half exists; client classes (`ClientProxy`, `CameraRunner`, `GuiCameraEditor`, `MinemaAPI`) must not be touched there.
- Blockbuster and Aperture client-to-server packets check `OpHelper.isPlayerOp(player)` in their server handlers; a non-op player's editor requests are silently dropped (single player with cheats, or the integrated server owner, passes).

### 0.4 MCP Bridge 1.1.0 cross-check

Sources read: `/tmp/mcpbridge-src/src/main/java/com/serial/mcpbridge/{BlockbusterTools,FilmTools,MinemaTools,ScreenshotTools,CoreTools,Ctx,ToolRegistry,CapturingSender,McpBridge}.java`, `client/{CamPlayer,ClientCapture}.java`.

Every Blockbuster / Metamorph / Minema member used there **exists with the same signature** in the checked-out versions:

| Used by MCP Bridge 1.1.0 | Source | OK |
|---|---|---|
| `CommonProxy.scenes` (`sceneFiles()`, `getScenes()`, `get(String, World)`, `save(String, Scene)`), `CommonProxy.manager` (`get(String)`, `records`) | `BB/CommonProxy.java:72,82`, `BB/recording/scene/SceneManager.java`, `BB/recording/RecordManager.java` | yes |
| `Scene`: `title`, `playing`, `replays`, `loops`, `startCommand`, `stopCommand`, `getId()`, `setId(String)`, `toNBT`, `fromNBT`, `copy(Scene)`, `goTo(int, boolean)` | `BB/recording/scene/Scene.java` | yes |
| `Replay(String)`, `id`, `name`, `morph`, `enabled`, `invincible`, `invisible` | `BB/recording/scene/Replay.java` | yes |
| `RecordUtils.getReplays()`, `isReplayExists(String)`, `replayFile(String)` | `BB/recording/RecordUtils.java:95-124` | yes |
| `Record(String)`, `frames`, `preDelay`, `postDelay`, `filename`, `fillMissingActions()`, `addAction(int, Action)`, `save(File)`, `getLength()` | `BB/recording/data/Record.java` | yes |
| `Frame` fields `x y z yaw yawHead pitch bodyYaw hasBodyYaw onGround isAirBorne isSneaking isSprinting motionX motionY motionZ` | `BB/recording/data/Frame.java:37-67` | yes |
| `new SwipeAction()`, `new MorphAction(AbstractMorph)`, `new InteractBlockAction(BlockPos)`, `new CommandAction(String)`, `new EquipAction(byte, ItemStack)` | `BB/recording/actions/*.java` | yes |
| `EntityActor.playback`, `RecordPlayer.record`, `RecordPlayer.tick` | `BB/common/entity/EntityActor.java:91`, `BB/recording/RecordPlayer.java:39,54` | yes |
| `MorphManager.INSTANCE.morphFromNBT(NBTTagCompound)`, `AbstractMorph.name` | `MM/api/MorphManager.java:36,203`, `MM/api/morphs/AbstractMorph.java:52` | yes |
| Reflection: `MinemaAPI.toggleRecording(boolean)`, `isRecording()`, `getCapturePath()`, `getVersion()`, `getMessage(Exception)`; `CaptureSession.singleton`, `getTime()`, `getFilename()`; `CaptureTime.getNumFrames()` (int), `getVideoTimeString()`, `getRealTimeString()`, `getAverageFPS()` (double); `Minema.instance`, `getConfig()`, `MinemaConfig.getConfigForge()`; `AbstractVideoHandler.customName` (public static String); `ConfigValue.get()` / `set(T)` | `MN/MinemaAPI.java`, `MN/CaptureSession.java`, `MN/client/util/CaptureTime.java`, `MN/Minema.java:64,137`, `MN/client/config/MinemaConfig.java:164`, `MN/client/modules/video/AbstractVideoHandler.java:26`, `MN/util/config/ConfigValue.java:96-98` | yes |
| All 21 config field names in `MinemaTools.CFG` (`frameRate`, `frameWidth`, `frameHeight`, `frameLimit`, `engineSpeed`, `syncEngine`, `recordGui`, `motionBlurLevel`, `heldFrames`, `preloadChunks`, `forcePreloadChunks`, `disableCulling`, `renderDistance`, `shaderpack`, `capturePath`, `videoEncoderPath`, `videoEncoderParams`, `useVideoEncoder`, `showOverlay`, `aaFastRenderFix`, `enableEncoderLogging`) | `MN/client/config/MinemaConfig.java` | yes |
| `EquipAction` slot index = `EntityEquipmentSlot.getSlotIndex()` | `BB/recording/actions/EquipAction.java:87-94` | yes, matches |

No signature mismatch. Three **behavioural problems** in 1.1.0 found while reading the Blockbuster side (not compile errors):

1. **Saving a scene that already exists spawns its actors.** `BlockbusterTools.scene()` calls `CommonProxy.scenes.get(name, world)`, which loads the scene *and registers it in the loaded map* (`SceneManager.java:190-216`). `BlockbusterTools.store()` then calls `CommonProxy.scenes.save(name, scene)`, which is `save(name, scene, Blockbuster.sceneSaveUpdate.get())` (default `true`, `Blockbuster.java:282`). With `reload == true` and the scene present in the map it runs `present.reload(present.getCurrentTick())` = `stopPlayback(true)` + `spawn(tick)` (`SceneManager.java:247-255`, `Scene.java:499-556,843-847`). `spawn` spawns every actor frozen at that tick and sets `playing = true`. After that `/scene play` answers "already playing" until `/scene stop`. This affects `bb_scene_add_actor`, `bb_scene_build`, `bb_scene_save` (when the scene is loaded) and `bb_scene_control set_*` on existing scene files. Fix: load with `CommonProxy.scenes.load(name)` (does not register), or save with the 3-argument `save(name, scene, false)`. (Derived from the code paths; confirm once in game.)
2. **Overwriting a recording does not invalidate client copies.** `bb_record_create` / `bb_record_frames` write the file and call `CommonProxy.manager.records.remove(name)`. Clients keep frames in `mchorse.blockbuster.ClientProxy.manager.records` and only ask the server when they have no copy (`BB/network/client/recording/ClientHandlerPlayback.java:42-69`, `EntityActor.readSpawnData`). The supported path is `CommonProxy.manager.records.put(name, record); RecordUtils.saveRecord(record);` which also calls `RecordUtils.unloadRecord(record)` → `PacketUnloadFrames` to every player that has it (`RecordUtils.java:286-324`; this is what `/record create` does, `BB/commands/record/SubCommandRecordCreate.java:69-70`).
3. `bb_scene_control goto` calls `Scene.goTo` on whatever `scenes.get` returns; when the scene is not playing it has no actors, so nothing happens. Use `spawn(tick)` first (see A.4).

Upstream bugs worth knowing: `Frame.toNBT` writes `motionX` into `MX`, `MY` and `MZ` (`Frame.java:465-467`), so `motionY`/`motionZ` are lost on save; `ItemUseBlockAction.toNBT` writes `hitX` into `HitX`, `HitY`, `HitZ` (`ItemUseBlockAction.java:179-181`).

---

## A. Blockbuster 2.7.2

### A.1 Entry points

`mchorse.blockbuster.Blockbuster` (`BB/Blockbuster.java`), `@Mod(modid = "blockbuster")`:

- `public static final String MOD_ID = "blockbuster"`, `MODNAME = "Blockbuster"`.
- `@Mod.Instance public static Blockbuster instance;` `@SidedProxy public static CommonProxy proxy;` `public static Logger LOGGER;` `public static L10n l10n`.
- Registered objects: `public static Item playbackItem, registerItem, actorConfigItem, gunItem;` `public static Item[] modelBlockItems = new Item[16];` `public static Block directorBlock, modelBlock, greenBlock, dimGreenBlock;`
- Config values (McLib `ValueBoolean/ValueInt/ValueFloat/ValueString`, read with `.get()`), the ones that matter for filming, with defaults read from `onConfigRegister` (`Blockbuster.java:238-363`): `recordingCountdown` (1.5 s), `recordUnloadTime` (2400 ticks), `recordUnload`, `recordSyncRate` (6), `recordCommands`, `recordAttackOnSwipe`, `sceneSaveUpdate` (true), `actorFallDamage`, `actorTrackingRange` (256), `actorRenderingRange`, `actorAlwaysRender`, `actorAlwaysRenderNames`, `actorSwishSwipe`, `actorFixY`, `actorDisableRiding`, `actorPlaybackBodyYaw`, `damageControl` (true), `damageControlDistance` (64), `modelBlockResetOnPlayback` (false), `modelBlockDisableRendering`, `modelFolderPath`, `debugPlaybackTicks`, `chromaSky`, `chromaSkyColor`.
- `public static String path(String path)`, `public static void reloadServerModels(boolean force)`.
- Server commands registered in `serverStarting` (`Blockbuster.java:402-416`): `/action`, `/damage`, `/record`, `/on_head`, `/spectate`, `/scene`, `/modelblock`, `/mount`. Client commands (`ClientCommandHandler`, `BB/ClientProxy.java:253-254`): `/model`, `/item_nbt`.
- `serverStopping`: `CommonProxy.manager.reset(); CommonProxy.damage.reset(); CommonProxy.scenes.reset();`

`mchorse.blockbuster.CommonProxy` (`BB/CommonProxy.java`), both sides:

```java
public static RecordManager manager = new RecordManager();          // server-side recordings
public static DamageControlManager damage = new DamageControlManager();
public static SceneManager scenes = new SceneManager();
public ModelHandler models;        // Blockbuster.proxy.models.models : Map<String, Model>
public ModelPack pack;             // Blockbuster.proxy.pack.models   : Map<String, IModelLazyLoader>
public BedrockLibrary particles;   // Snowstorm schemes, config/blockbuster/models/particles
public BlockbusterFactory factory; // Metamorph factory (factory.section = BlockbusterSection)
public static File configFile;     // <game dir>/config/blockbuster
public void loadModels(boolean force)
```

Registration facts (`CommonProxy.java:117-204`): block `blockbuster:model` (`BlockModel`), `blockbuster:director`, `blockbuster:green`, `blockbuster:dim_green`; items `blockbuster:playback`, `blockbuster:actor_config`, `blockbuster:gun`, register item; tile entity ids `"blockbuster_model_tile_entity"` and `"blockbuster_director_tile_entity"`; entity **`blockbuster:actor`** (`EntityActor`, name `"blockbuster.Actor"`, with spawn egg, tracking range = `actorTrackingRange`), `blockbuster:projectile`; trackers `"aperture_tracker"` (`MorphTracker`) and `"apcam"` (`ApertureCamera`).

`mchorse.blockbuster.ClientProxy extends CommonProxy` (`@SideOnly(Side.CLIENT)`, `BB/ClientProxy.java:85-98`): `public static RecordManager manager` (client copy of records, frames only), `public static ActorsPack actorPack`, `GuiRecordingOverlay recordingOverlay`, `GuiBlockbusterPanels panels`, `RenderCustomActor actorRenderer`, `TileEntityModelRenderer modelRenderer`, `KeyboardHandler keys`, `BlockbusterTree tree` (file tree of skins, resource domain `b.a`), `AudioLibrary audio` (`config/blockbuster/audio`), `File skinsFolder`.

Network: `mchorse.blockbuster.network.Dispatcher` (`BB/network/Dispatcher.java:119-251`): `public static final AbstractDispatcher DISPATCHER`, `sendToTracked(Entity, IMessage)`, `sendTo(IMessage, EntityPlayerMP)`, `sendToServer(IMessage)`, `sendToAll(IMessage)`, `sendToAllAround(IMessage, NetworkRegistry.TargetPoint)`.

Tick wiring (`BB/recording/capturing/ActionHandler.java:455-485`): `ServerTickEvent` phase END → `CommonProxy.manager.tick(); CommonProxy.scenes.tick();`; `WorldTickEvent` phase START (server worlds) → `CommonProxy.scenes.worldTick(world)`.

### A.2 Recordings

Files: `<world save>/blockbuster/records/<name>.dat` (gzip NBT; `Utils.serverFile`, `BB/recording/Utils.java:14-24`, root = `DimensionManager.getCurrentSaveRootDirectory()`). Past copies `<name>.dat~1` … `~5` are rotated on every `save(file, true)`. Bundled read-only records: classpath `/assets/blockbuster/records/<name>.dat`.

#### `mchorse.blockbuster.recording.RecordManager` (`BB/recording/RecordManager.java`)

```java
public Map<String, Record> records;                       // loaded records by filename
public Map<String, FrameChunk> chunks;                    // client->server frame upload buffers
public Map<EntityPlayer, RecordRecorder> recorders;       // players recording right now
public Map<EntityLivingBase, RecordPlayer> players;       // entities playing right now
public Map<EntityPlayer, ScheduledRecording> scheduled;   // countdown before recording

public List<Action> getActions(EntityPlayer player)       // recorder.actions of this tick, or null
public boolean record(String filename, EntityPlayer player, Mode mode, boolean teleportBack, boolean notify, Runnable runnable)
public boolean record(String filename, EntityPlayer player, Mode mode, boolean teleportBack, boolean notify, int offset, Runnable runnable)
public boolean halt(EntityPlayer player, boolean hasDied, boolean notify)
public boolean halt(EntityPlayer player, boolean hasDied, boolean notify, boolean canceled)
public RecordPlayer play(String filename, EntityLivingBase actor, Mode mode, boolean kill)
public RecordPlayer play(String filename, EntityLivingBase actor, Mode mode, int tick, boolean kill)
public void stop(RecordPlayer actor)
public boolean cancel(EntityPlayer player)                // halt(player, false, true, true)
public void reset()                                       // saves dirty records, clears everything
public void abort(EntityPlayer player)                    // on logout
public Record get(String filename) throws Exception       // cached or loaded from file (FileNotFoundException)
@SideOnly(Side.CLIENT) public Record getClient(String filename) // cache or bundled asset, else null
public void tick()                                        // unload timer + scheduled countdowns
public void rename(String old, Record record)
```

Semantics read from the bodies:

- `record(...)`: `record()` on a player who is already recording *stops* the current recording (`halt` returns true → `record` returns false), so the same call toggles. Empty filename → error, false. A filename already being recorded by someone else → false. Server side it stores `player.writeEntityToNBT` into `Record.playerData`, registers damage control, and schedules the start after `Blockbuster.recordingCountdown * 20` ticks (`ScheduledRecording`); when the countdown ends `runnable` runs, the recorder is added to `recorders` and `PacketPlayerRecording(true, filename, offset, false)` is sent. `(EntityPlayerMP) player` casts mean a real, connected player is required. `offset > 0` = append/overwrite from that tick.
- `halt(...)`: cancels a scheduled recording, or stops the active one. Unless `canceled`, the new `Record` is merged with the old one (`recorder.applyOld(oldRecord)`) and put in `records` (in memory, `dirty` — it reaches the disk when it is unloaded, on `reset()`, or via `RecordUtils.saveRecord`). `MorphAPI.demorph(player)` is called. `hasDied` appends `DamageAction(200)`.
- `play(...)`: returns `null` if the entity is already playing, the record is missing (`recording.not_recorded` broadcast), or it has no frames. Otherwise creates `RecordPlayer`, sets `tick`, `kill`, applies the frame of `tick` with `force = true`, calls `EntityUtils.setRecordPlayer(actor, playback)` and registers it in `players`. It does **not** spawn the entity.
- `stop(RecordPlayer)`: if `kill`: actor `setDead()` (fake players are logged out; a real player gets `PacketPlayback(..., false, ...)`); else tracked clients get `PacketPlayback(id, false, realPlayer, "")`. Removes from `players`, clears the entity's record player.
- `tick()`: when `Blockbuster.recordUnload` is on, every loaded record's `unload` counter is decremented; at 0 the record is removed, `RecordUtils.unloadRecord` is called and it is saved if `dirty`. `Record.resetUnload()` is called whenever a player uses the record.

#### `mchorse.blockbuster.recording.RecordUtils` (`BB/recording/RecordUtils.java`), all `public static`

```java
void broadcastMessage(String message)
void broadcastMessage(String string, Object... args)
void broadcastMessage(ITextComponent message)
void broadcastError(String string, Object... objects)
void broadcastInfo(String string, Object... objects)
boolean isReplayExists(String filename)          // file exists || manager.records.containsKey
File replayFile(String filename)                 // Utils.serverFile("blockbuster/records", filename)
InputStream getLocalReplay(String filename)      // classpath /assets/blockbuster/records/<name>.dat
List<String> getReplays()                        // names (no extension) of *.dat in the records folder
List<String> getReplayIterations(String replay)  // suffixes of <replay>.dat~N backups
void sendRecordTo(String filename, EntityPlayerMP player)
void sendRecordTo(String filename, EntityPlayerMP player, int callbackID)   // PacketFramesLoad (frames + delays only)
void sendRequestedRecord(int id, String filename, EntityPlayerMP player)    // PacketRequestedFrames
void unloadRecord(Record record)                 // PacketUnloadFrames to players that have it
void saveRecord(Record record) throws IOException                       // (record, true, true)
void saveRecord(Record record, boolean unload) throws IOException       // (record, true, unload)
void saveRecord(Record record, boolean savePast, boolean unload) throws IOException // dirty=false; save; optional unload
void dirtyRecord(Record record)                  // dirty = true; unloadRecord
List<Frame> discontinuityEulerFilter(List<Frame> frames, int from, int to, Frame.RotationChannel channel)
void applyFrameOnEntity(EntityLivingBase entity, Record record, int tick) // apply + PacketApplyFrame to all players
```

Sync model: the server keeps per-player knowledge of which records the client has in the `IRecording` capability (`BB/capabilities/recording/`). A client that lacks a record asks with `PacketRequestFrames`; the server answers with frames and pre/post delay. **Actions never go to clients for playback** (only to the record editor on request); actions are executed on the server.

#### `mchorse.blockbuster.recording.data.Record` (`BB/recording/data/Record.java`)

```java
public static final short SIGNATURE = 148;
public String filename;
public short version = SIGNATURE;
public int preDelay = 0;                 // ticks the actor waits on frame 0 before playing
public int postDelay = 0;                // ticks it stays on the last frame
public List<List<Action>> actions;       // one entry per tick; an entry is null or a list of actions
public List<Frame> frames;               // one per tick
public NBTTagCompound playerData;        // player entity NBT captured at record time (may be null)
public int unload;                       // unload countdown
public boolean dirty;

public Record(String filename)
public void setReplay(Replay replay)     public Replay getReplay()
public int getFullLength()               // preDelay + getLength() + postDelay
public int getLength()                   // max(actions.size(), frames.size())
public List<Action> getActions(int tick) // null when out of range or empty
public Action getAction(int tick, int index)
public List<List<Action>> getActions(int fromTick, int toTick, int fromIndex, int toIndex)
public List<List<Action>> getActions(int fromTick, int toTick)
public int getActionIndex(int tick, Action action)
public int[] findAction(Action action)
public Frame getFrame(int tick)          public Frame getFrameSafe(int tick)
public void resetUnload()
public void applyFrame(int tick, EntityLivingBase actor, boolean force)
public void applyFrame(int tick, EntityLivingBase actor, boolean force, boolean realPlayer)
public void applyAction(int tick, EntityLivingBase actor)
public void applyAction(int tick, EntityLivingBase actor, boolean safe)   // safe: only Action.isSafe()
public FoundAction seekMorphAction(int tick, MorphAction last)
public void applyPreviousMorph(EntityLivingBase actor, Replay replay, int tick, MorphType type)
public void reset(EntityLivingBase actor)
public void addAction(int tick, Action action)                 // actions.get(tick) must exist: call fillMissingActions() first
public void addAction(int tick, int index, Action action)      // index -1 = append
public void addActionCollection(int tick, List<List<Action>> actions)
public void addActionCollection(int tick, int index, List<List<Action>> actions)
public void addActions(int tick, List<Action> actions)
public void removeAction(int tick, int index)
public void removeActions(int fromTick, List<List<Action>> actions)
public void removeActions(int fromTick, int toTick, int fromIndex, int toIndex)
public void replaceAction(int tick, int index, Action action)
public Record clone()
public void save(File file) throws IOException                 // save(file, true)
public void save(File file, boolean savePast) throws IOException
public void load(File file) throws IOException
public void load(NBTTagCompound compound)
public void reverse()
public void fillMissingActions()                               // pads actions with null up to frames.size()
public static enum MorphType { REGULAR, PAUSE, FORCE }
```

`tick` arguments of `Record` are **frame indices** (0-based, without `preDelay`). `RecordPlayer.tick` includes `preDelay`.

File NBT written by `save` (`Record.java:1044-1106`):

| Key | Type | Meaning |
|---|---|---|
| `Version` | short | 148 |
| `PreDelay`, `PostDelay` | int | |
| `Actions` | compound | id map: key = numeric action id as string, value = action registry name |
| `PlayerData` | compound | optional |
| `Frames` | list of compound | one per tick: the `Frame` keys below, plus optional `Action` = list of action compounds; each action compound = the action's own keys + `Type` (byte id) |

`load` accepts `Action` as a single compound (old format) or a list, and resolves `Type` through the `Actions` map when it is present (so ids are stable across versions).

#### `mchorse.blockbuster.recording.data.Frame` (`BB/recording/data/Frame.java`)

| Field | Type | NBT key (type) | Notes |
|---|---|---|---|
| `x`, `y`, `z` | double | `X`, `Y`, `Z` (double) | feet position |
| `motionX/Y/Z` | double | `MX`, `MY`, `MZ` (float) | upstream bug: all three are written from `motionX` |
| `yaw` | float | `RX` | body/entity yaw |
| `pitch` | float | `RY` | |
| `yawHead` | float | `RZ` | |
| `hasBodyYaw`, `bodyYaw` | boolean, float | `RW` (only when `hasBodyYaw`) | `renderYawOffset` |
| `isMounted`, `mountYaw`, `mountPitch` | boolean, float | `MRX`, `MRY` (only when mounted) | |
| `fallDistance` | float | `Fall` | |
| `isAirBorne` | boolean | `Airborne` | |
| `flyingElytra` | boolean | `Elytra` | |
| `isSneaking` | boolean | `Sneaking` | |
| `isSprinting` | boolean | `Sprinting` | |
| `onGround` | boolean | `Ground` | |
| `activeHands` | int | `Hands` (byte, only when > 0) | 0 none, 1 main hand, 2 off hand |
| `roll` | float | `Roll` (only when != 0) | camera roll for first-person playback |
| `hotbarSlot`, `foodLevel`, `totalExperience` | private int | `HotbarSlot`, `FoodLevel`, `TotalExperience` (int) | |

Methods: `public void fromPlayer(EntityPlayer player)` (reads the mount when riding; client side also reads `CameraHandler.getRoll()`), `public void apply(EntityLivingBase actor, boolean force)`, `public void apply(EntityLivingBase actor, @Nullable Replay replay, boolean force)`, `public Frame copy()`, `toBytes/fromBytes(ByteBuf)`, `toNBT/fromNBT(NBTTagCompound)`, `public enum RotationChannel { HEAD_YAW, HEAD_PITCH, BODY_YAW }`, `public static DataParameter<Byte> FLAGS`.

Yaw convention is Minecraft's: 0 = south (+Z), 90 = west, 180 = north, 270 = east. Walking speeds for synthetic recordings (from MCP Bridge 1.1.0, not from Blockbuster): 0.216 walk, 0.28 sprint, 0.065 sneak blocks per tick.

#### `mchorse.blockbuster.recording.RecordPlayer` (`BB/recording/RecordPlayer.java`)

```java
public Record record;  public Mode mode;  public EntityLivingBase actor;
public int tick = 0;            // playback tick INCLUDING record.preDelay
public boolean kill = false;    // remove the actor when playback stops
public boolean playing = true;
public boolean sync = false;    // paused-at-end instead of finishing (camera editor sync)
public boolean realPlayer;      // the "actor" is a real player
public Queue<IMessage> unsentPackets;   public boolean actorUpdated;

public RecordPlayer(Record record, Mode mode, EntityLivingBase actor)
public Replay getReplay()                 public void setReplay(Replay replay)
public RecordPlayer realPlayer()
public boolean isFinished()               // tick - preDelay - postDelay >= record.getLength(); with sync it pauses and returns false
public int getTick()                      // max(0, tick - preDelay)
public Frame getCurrentFrame()
public void playActions()                 // applies actions of the current tick when mode is ACTIONS or BOTH
public void next()   public void next(EntityLivingBase actor)   // applies frame (FRAMES/BOTH), tick++
public void pause()                       // playing=false, noClip=true, invulnerable; sends PacketActorPause
public void resume(int tick)              // tick < 0 keeps the current tick
public void goTo(int tick, boolean actions)
public void startPlaying(String filename, boolean kill)
public void startPlaying(String filename, int tick, boolean kill)   // sends PacketPlayback to tracking clients
public void stopPlaying()                 // CommonProxy.manager.stop(this)
public void applyFrame(int tick, EntityLivingBase target, boolean force)  // tick includes preDelay; clamped
public void applyAction(int tick, EntityLivingBase target, boolean safe)
public void sendToTracked(IMessage packet)   // queued until the entity is in the world
public void checkAndSpawn()                  // spawns the actor / logs in the fake player, flushes queued packets
```

`mchorse.blockbuster.recording.data.Mode`: `ACTIONS, FRAMES, BOTH` (which half `RecordPlayer.next()` / `playActions()` applies). As used in the sources: scenes and `/action play` play actors with `Mode.BOTH`; `/action record` and scene recording call `manager.record(..., Mode.ACTIONS, ...)`; client-side `RecordPlayer`s are created with `Mode.FRAMES`.

`mchorse.blockbuster.recording.RecordRecorder` (`BB/recording/RecordRecorder.java`): `public Record record; public List<Action> actions; public Mode mode; public int tick = 0; public int offset = 0; public boolean teleportBack; public PlayerTracker tracker;` `RecordRecorder(Record, Mode, EntityPlayer, boolean teleportBack)`, `record(EntityPlayer)` (called every tick for recording players), `stop(EntityPlayer)`, `applyOld(Record oldRecord)`.

`mchorse.blockbuster.utils.EntityUtils`: `public static RecordPlayer getRecordPlayer(EntityLivingBase entity)`, `public static void setRecordPlayer(EntityLivingBase entity, RecordPlayer playback)` (`BB/utils/EntityUtils.java:61,80`). For an `EntityActor` this is the `playback` field.

### A.3 Actions

`mchorse.blockbuster.recording.actions.ActionRegistry` (`BB/recording/actions/ActionRegistry.java`):

```java
public static final BiMap<Class<? extends Action>, Byte> CLASS_TO_ID;
public static final BiMap<String, Class<? extends Action>> NAME_TO_CLASS;
public static final Map<String, Byte> NAME_TO_ID;
public static Action fromType(byte type) throws Exception     // new instance by id
public static Action fromName(String name) throws Exception   // new instance by registry name (no-arg constructor)
public static byte getType(Action action)                     // -1 when null/unknown
public static int getRegisterdActionCount()   public static int getMaxID()
public static void toByteBuf(Action action, ByteBuf buffer)   public static Action fromByteBuf(ByteBuf buffer)
public static void register(String name, Class<? extends Action> clazz)
```

Create an action from name + NBT: `Action a = ActionRegistry.fromName(name); a.fromNBT(tag);` Name of an instance: `ActionRegistry.NAME_TO_CLASS.inverse().get(a.getClass())`.

`mchorse.blockbuster.recording.actions.Action` (abstract, `BB/recording/actions/Action.java`): `apply(EntityLivingBase actor)`, `applyWithForce(EntityLivingBase)`, `changeOrigin(double rotation, double newX, double newY, double newZ, double firstX, double firstY, double firstZ)`, `flip(String axis, double coordinate)`, `copyActor(EntityLivingBase actor, EntityPlayer player, Frame frame)`, `fromBuf/toBuf(ByteBuf)`, `fromNBT/toNBT(NBTTagCompound)`, `isSafe()`. Actions run on the **server**; for an `EntityActor` the acting player is `actor.fakePlayer`.

| Registry name | Id | Class (`mchorse.blockbuster.recording.actions.`) | Constructors | NBT keys (type): meaning |
|---|---|---|---|---|
| `chat` | 1 | `ChatAction` | `()`, `(String message)` | `Message` (string): broadcast to all players through `RecordUtils.broadcastMessage(getMessage(actor))` (`getMessage` prepends `Blockbuster.recordChatPrefix`, `ChatAction.java:29-45`) |
| `swipe` | 2 | `SwipeAction` | `()` | none: swings the main hand |
| `drop` | 3 | `DropAction` | `()`, `(ItemStack item)` | `Data` (compound): item stack NBT thrown from the eyes |
| `equip` | 4 | `EquipAction` | `()`, `(byte armorSlot, ItemStack item)`, `(byte armorSlot, byte hotbarSlot, ItemStack item)` | `Slot` (byte): `EntityEquipmentSlot.getSlotIndex()` → 0 mainhand, 1 feet, 2 legs, 3 chest, 4 head, 5 offhand; `HotbarSlot` (byte, optional); `Data` (compound, optional): item NBT, absent = empty the slot |
| `shoot_arrow` | 5 | `ShootArrowAction` | `()`, `(int charge)` | `Charge` (byte) |
| `place_block` | 7 | `PlaceBlockAction` extends `InteractBlockAction` | `()`, `(BlockPos pos, byte metadata, String block)` | `X`, `Y`, `Z` (int); `Meta` (byte); `Block` (string, registry name) |
| `mounting` | 8 | `MountingAction` | `()`, `(UUID target, boolean isMounting)` | `Most`, `Least` (long): entity UUID (falls back to a 5-block ray trace); `Mounting` (boolean): mount / dismount |
| `interact_block` | 9 | `InteractBlockAction` | `()`, `(BlockPos pos)` | `X`, `Y`, `Z` (int): right-click (`onBlockActivated`) |
| `break_block` | 10 | `BreakBlockAction` extends `InteractBlockAction` | `()`, `(BlockPos pos, boolean drop)` | `X`, `Y`, `Z`; `Drop` (boolean) |
| `morph` | 12 | `MorphAction` | `()`, `(AbstractMorph morph)` | `Morph` (compound): Metamorph morph NBT; absent = demorph |
| `attack` | 13 | `AttackAction` extends `DamageAction` | `()`, `(float damage)` | `Damage` (float, optional): damages the entity the actor looks at within 5 blocks |
| `damage` | 14 | `DamageAction` | `()`, `(float damage)` | `Damage` (float): the actor takes this damage |
| `morph_action` | 15 | `MorphActionAction` | `()` | none: triggers the morph's action |
| `command` | 16 | `CommandAction` | `()`, `(String command)` | `Command` (string): executed with a `CommandSender` wrapping the actor (a player actor is opped for the call in 2.7.2) |
| `break_animation` | 17 | `BreakBlockAnimation` extends `InteractBlockAction` | `()`, `(BlockPos pos, int progress)` | `X`, `Y`, `Z`; `Progress` (int) |
| `use_item` | 18 | `ItemUseAction` | `()`, `(EnumHand hand)` | `Hand` (byte): 0 main, 1 off |
| `use_item_block` | 19 | `ItemUseBlockAction` extends `ItemUseAction` | `()`, `(BlockPos pos, EnumHand hand, EnumFacing facing)`, `(BlockPos, EnumHand, EnumFacing, float hitX, float hitY, float hitZ)` | `Hand`; `PosX`, `PosY`, `PosZ` (int); `Facing` (byte, `EnumFacing.ordinal()`); `HitX`, `HitY`, `HitZ` (float) |
| `use_gun` | 20 | `ShootGunAction` | `()`, `(ItemStack stack)` | `Stack` (compound): gun item |
| `hotbar_change` | 21 | `HotbarChangeAction` | `()`, `(int slotToChange, ItemStack newItemStack)` | `Slot` (int, optional); `ItemStack` (compound, optional) |
| `interact_entity` | 22 | `InteractEntityAction` extends `ItemUseAction` | `()`, `(EnumHand hand)` | `Hand` |
| `close_container` | 23 | `CloseContainerAction` | `()` | none |

Ids 22 and 23 come from `NEXT_ID = 22` followed by two `register(name, class)` calls (`ActionRegistry.java:198-201`). Verbatim `toNBT`/`fromNBT` bodies: Appendix B.1. The `apply` bodies were read for `chat`, `swipe`, `drop`, `equip`, `place_block`, `mounting`, `interact_block`, `break_block`, `morph`, `attack`, `damage`, `command`; the one-line meanings of the other rows are **(inferred)** from class and key names.

### A.4 Scenes

Files: `<world save>/blockbuster/scenes/<name>.dat` (gzip NBT).

#### `mchorse.blockbuster.recording.scene.SceneManager` (`BB/recording/scene/SceneManager.java`)

```java
public Map<String, Scene> getScenes()                       // COPY of the loaded (i.e. playing/just-loaded) scenes
public static boolean isValidFilename(String filename)
public void reset()
public void worldTick(World world)                          // per world: checkAndSpawn + playActions
public void tick()                                          // ticks scenes; REMOVES every scene with playing == false
public boolean play(String filename, World world)           // get + startPlayback(0)
public void record(String filename, String record, EntityPlayerMP player)
public void record(String filename, String record, int offset, EntityPlayerMP player)
public boolean toggle(String filename, World world)         // loaded -> stopPlayback(true), returns false; else play
public Scene get(String filename, World world)              // loaded instance, or load + setWorld + setSender + register; null if no file
public Scene load(String filename) throws IOException       // fresh instance from file, NOT registered; null if no file
public void save(String filename, Scene scene) throws IOException                 // reload = Blockbuster.sceneSaveUpdate.get()
public void save(String filename, Scene scene, boolean reload) throws IOException
public boolean rename(String from, String to)               // file rename only
public boolean remove(String filename)                      // file delete only
public List<String> sceneFiles()                            // names of *.dat in blockbuster/scenes
```

Lifecycle rules:

- A `Scene` stays in the manager only while `playing`. `tick()` runs at the end of every server tick and drops the others, so an instance returned by `get` is short-lived unless you start or spawn it in the same tick.
- `save(filename, scene, true)` on a loaded scene: `present.copy(scene)` then `present.reload(present.getCurrentTick())` → actors are respawned **paused** and `playing` becomes true. Pass `false` to only write the file.
- `record(scene, recordName, offset, player)`: records `player` into the replay whose `id` equals `recordName` while all other replays of the scene play (`scene.startPlayback(record, offset)`), then `replay.apply(player)`.

#### `mchorse.blockbuster.recording.scene.Scene` (`BB/recording/scene/Scene.java`)

Fields:

```java
public static long lastUpdate;                       // model blocks reset marker
private String id = "";                              // getId()/setId(String): the file name
public List<Replay> replays;
public String title = "";
public String startCommand = "";                     // run through the scene's ICommandSender on start
public String stopCommand = "";                      // run on stop
public boolean loops;
private AudioHandler audioHandler;                   // getAudio()/setAudio(String), getAudioShift()/setAudioShift(int), getAudioState()
public boolean playing;
public Map<Replay, RecordPlayer> actors;             // live actors while playing (key = replay object)
public int actorsCount = 0;
private ICommandSender sender;                       // setSender(ICommandSender); SceneManager uses new SceneSender(scene)
private int tick = 0;                                // getTick()
private boolean wasRecording;  private boolean paused;
private World world;                                 // setWorld(World)/getWorld(); MUST be set before startPlayback/spawn
private List<PlayerState> targetPlayers;             // players controlled through Replay.target
```

Methods:

```java
public boolean isPlayerTargetPlayback(EntityPlayer player)   public List<EntityPlayer> getTargetPlaybackPlayers()
public String getAudio()   public void setAudio(String audio)
public int getAudioShift() public void setAudioShift(int audioShift)   // ticks
public AudioState getAudioState()
public String getId()      public void setId(String id)
public void setWorld(World world)   public World getWorld()
public int getTick()                 // scene tick counter (advances while playing and not paused)
public int getCurrentTick()          // RecordPlayer.tick of the first unfinished, alive actor, else 0
public void setSender(ICommandSender sender)
public Replay getByFile(String filename)       // replay whose id equals filename
public int getMaxLength()                      // max Record.getFullLength() over replays (loads records)
public void tick()   public void worldTick(World world)
public boolean areActorsFinished()   public boolean checkActors()
public void startPlayback(int tick)            // normal playback from tick
public void startPlayback(String exception, int tick)   // all replays except the one being recorded
public boolean spawn(int tick)                 // spawn all actors PAUSED at tick (playing = true, paused = true)
public void stopPlayback(boolean triggered)
public boolean togglePlayback()                // returns the new playing state
public boolean isPlaying()                     // any actor with RecordPlayer.playing
public void pause()   public void resume(int tick)   // tick < 0 = keep
public void goTo(int tick, boolean actions)
public void reload(int tick)                   // stopPlayback(true) + spawn(tick)
public boolean dupe(int index)                 // duplicates a replay with the next free record suffix
public String getNextBaseSuffix(String filename)   public String getNextSuffix(String filename)
public void setupIds()   public void renamePrefix(String newPrefix)
public void renamePrefix(@Nullable String oldPrefix, String newPrefix, Function<String, String> process)
public void sendCommand(String command)
public void logTicks()   public void syncAudio(EntityPlayerMP player)
public void copy(Scene scene)                  // copies replays (deep), loops, title, commands, audio
public void fromNBT(NBTTagCompound compound)   public void toNBT(NBTTagCompound compound)
public void fromBuf(ByteBuf buffer)            public void toBuf(ByteBuf buffer)
```

Scene NBT (`Scene.java:1036-1077`, `BB/audio/AudioHandler.java:301-333`):

| Key | Type | Meaning |
|---|---|---|
| `Actors` | list of compound | one `Replay` each (keys below) |
| `Loops` | boolean | |
| `Title` | string | |
| `StartCommand`, `StopCommand` | string | |
| `Audio` | string | optional; `.wav` file name without extension in the **client's** `config/blockbuster/audio/` |
| `AudioShift` | int (ticks) | optional; an old float value is read as seconds × 20 |

What the playback methods do (all **server thread**; all are no-ops on a remote world):

- `startPlayback(int tick)`: returns silently if already `playing` or there are no replays; broadcasts `director.empty_filename` and returns if any replay has an empty `id`. Otherwise `collectActors(null)`, then for every actor `RecordPlayer.startPlaying(replay.id, tick, !loops)`, `playing = true`, runs `startCommand`, registers damage control on the first actor, starts audio at `tick`. Actions before `tick` are not replayed; use `spawn(tick)` + `resume(tick)` when earlier morph actions matter.
- `collectActors`: for every replay with `enabled`: if `target` is not empty, a real player is controlled (`"@r"` = random online player, `"@<team>"` = first member of that scoreboard team, otherwise a user name); else if `fake`, a fake `EntityPlayerMP` is created (profile from a `PlayerMorph` or the replay name); otherwise `new EntityActor(world)` with `wasAttached = true`. Then `CommonProxy.manager.play(replay.id, actor, Mode.BOTH, 0, true)`, `player.setReplay(replay)`, `replay.apply(actor)`. A replay whose record is missing is skipped (but a missing record for a `target` replay throws a NullPointerException at `Scene.java:725`). Entities enter the world on the next `worldTick` (`RecordPlayer.checkAndSpawn`).
- `tick()`: advances actors, and every 4 ticks `checkActors()`: when all actors are finished or dead and the scene neither loops nor records, `stopPlayback(false)`. With `loops`, finished actors restart from 0.
- `stopPlayback(boolean triggered)`: all actors `kill = true; stopPlaying()` (actors are removed), damage control is restored, target players get their inventory/XP/food back, audio stops, `actors` is cleared, `playing = false`, `stopCommand` runs.
- `spawn(tick)`: stops first if actors exist; spawns actors with `playing = false`, `sync = true`, paused on `tick`, replays actions `0..tick` and the last morph; sets `playing = true`, `paused = true`. Returns false when there are no replays or an empty id.
- `pause()` / `resume(tick)` / `goTo(tick, actions)`: forwarded to every `RecordPlayer` plus audio. `goTo` with `tick == 0` re-applies the replay settings (morph, name).

`mchorse.blockbuster.network.common.scene.sync.PacketScenePlay` (client → server, op only) maps the camera editor to these calls (`BB/network/server/scene/sync/ServerHandlerScenePlay.java`): `PLAY = 1` → `if (!scene.playing) scene.spawn(tick); scene.resume(tick);`, `STOP = 0` → `stopPlayback(true)`, `PAUSE = 2` → `pause()`, `START = 3` → `spawn(tick)`, `RESTART = 4` → `reload(tick)`. `PacketSceneGoto(location, tick, actions)` → `scene.goTo(tick, actions)`.

#### `mchorse.blockbuster.recording.scene.Replay` (`BB/recording/scene/Replay.java`)

| Field | Type | Default | NBT key | Notes |
|---|---|---|---|---|
| `id` | String | `""` | `Id` (string) | record file name |
| `name` | String | `""` | `Name` (string) | name tag; colour codes processed |
| `target` | String | `""` | `Target` (string) | real player to control instead of an actor |
| `morph` | `AbstractMorph` | null | `Morph` (compound) | written only when not null |
| `invincible` | boolean | false | `Invincible` | |
| `invisible` | boolean | false | `Invisible` | |
| `enableBurning` | boolean | true | `EnableBurning` | read unconditionally: **absent key = false** |
| `enabled` | boolean | true | `Enabled` | read only when present |
| `fake` | boolean | false | `Fake` | fake player instead of actor |
| `teleportBack` | boolean | true | `TP` | written only when false |
| `health` | float | 20 | `Health` | written only when != 20 |
| `foodLevel` | int | 20 | `FoodLevel` | written only when != 20 |
| `totalExperience` | int | 0 | `TotalExperience` | written only when != 0 |
| `renderLast` | boolean | false | `RenderLast` | written only when true |
| `playBackXPFood` | boolean | false | `PlaybackXPFoodLevel` | written only when true |

Methods: `Replay()`, `Replay(String id)`, `apply(EntityLivingBase)`, `apply(EntityActor)` (name tag, invulnerability, `actor.morph(copy, false)`, `invisible`, `enableBurning`, max health when > 20, health, `renderLast`, `notifyPlayers()`), `apply(EntityPlayer)` (morph, health, food, XP), `toNBT/fromNBT`, `toBuf/fromBuf`, `equals`, `copy()`.

Other scene classes: `SceneLocation` (`BB/recording/scene/SceneLocation.java`: `SceneLocation()`, `SceneLocation(Scene)`, `SceneLocation(String filename)`, `getScene()`, `getFilename()`, `isEmpty()`, `isScene()`), `SceneSender` (the `ICommandSender` used for start/stop commands).

### A.5 Actors

`mchorse.blockbuster.common.entity.EntityActor extends EntityCreature implements IEntityAdditionalSpawnData, IMorphProvider, IRenderLast` (`BB/common/entity/EntityActor.java`), entity id `blockbuster:actor`.

```java
public boolean invisible = false;          // custom invisibility flag (synced with PacketModifyActor / spawn data)
public EntityFakePlayer fakePlayer;        // creative fake player used for item/block actions
public RecordPlayer playback;              // null when idle
public Morph morph = new Morph();          // mchorse.metamorph.api.Morph holder: morph.get(), morph.set(m), morph.setDirect(m)
public boolean isMounted;
public boolean wasAttached;                // true for scene actors: such an actor without playback kills itself when sent to a client
public boolean manual = false;             // record editor drives the actor
public int pauseOffset = -1;  public AbstractMorph pausePreviousMorph;  public int pausePreviousOffset = -1;
public boolean forceMorph = false;
public float prevRoll, roll;
public boolean renderLast;
public boolean enableBurning;
public Queue<PacketModifyActor> modify;

public EntityActor(World worldIn)
public AbstractMorph getMorph()
public boolean isPlaying()                 // playback != null && playing && !isFinished()
public void applyModifyPacket(PacketModifyActor message)
public void modify(AbstractMorph morph, boolean invisible, boolean notify)   // sets morph + invisible; notify -> notifyPlayers()
public void morph(AbstractMorph morph, boolean force)
public void morphPause(AbstractMorph morph, int offset, AbstractMorph previous, int previousOffset, boolean resume)
public void applyPause(AbstractMorph morph, int offset, AbstractMorph previous, int previousOffset, boolean resume)
public void notifyPlayers()                // ONLY when !manual && playback != null: playback.sendToTracked(new PacketModifyActor(this))
public void readEntityFromNBT(NBTTagCompound tag)   public void writeEntityToNBT(NBTTagCompound tag)
public void writeSpawnData(ByteBuf buffer)          public void readSpawnData(ByteBuf buffer)
```

- Entity NBT added to the vanilla `EntityCreature` keys: `Morph` (compound), `Invisible`, `EnableBurning`, `WasAttached` (booleans). So `/summon blockbuster:actor ~ ~ ~ {Morph:{Name:"blockbuster.fred"},CustomName:"Bob",NoAI:1b}` works.
- `canDespawn()` returns false. `isBurning()` honours `enableBurning`. Right-click with an empty hand mounts the player unless `actorDisableRiding`.
- Syncing a morph change of an idle actor (no playback): `notifyPlayers()` does nothing, send the packet yourself: `Dispatcher.sendToTracked(actor, new PacketModifyActor(actor))` (`BB/network/common/PacketModifyActor.java`). The initial spawn packet already carries morph, `invisible`, `enableBurning`, `noClip`, playback state, invulnerability and `renderLast`.
- Invulnerability is vanilla `setEntityInvulnerable(boolean)`. `noClip` is set by `RecordPlayer.pause()` and cleared by `resume`/`stopPlaying`.
- While it has a playback, the actor's position comes from frames every tick (`onLivingUpdate`); teleporting a playing actor has no lasting effect. Move the recording instead (`/record origin`).
- `/action play <filename> [invincibility] [morph_nbt]` = `CommandAction.actorFromArgs` → `new EntityActor(world); actor.modify(morph, false, true); actor.setEntityInvulnerable(invincible);` then `CommonProxy.manager.play(filename, actor, Mode.BOTH, true); world.spawnEntity(actor);` (`BB/commands/action/SubCommandActionPlay.java:46-53`). The actor dies at the end (`kill = true`).

### A.6 Model blocks

Block `blockbuster:model` = `Blockbuster.modelBlock` (`mchorse.blockbuster.common.block.BlockModel`), block state property `BlockModel.LIGHT` = `PropertyInteger "light"` 0..15 stored as metadata. `createNewTileEntity` returns `new TileEntityModel(this.lastYaw)`. Tile entity `mchorse.blockbuster.common.tileentity.TileEntityModel extends TileEntity implements ITickable, IRenderLast, IByteBufSerializable` (`BB/common/tileentity/TileEntityModel.java`):

```java
public Morph morph = new Morph();           // default: {Name:"blockbuster.fred"}
public EntityLivingBase entity;             // client-side dummy EntityActor used for rendering
public TileEntityModel()   public TileEntityModel(float yaw)     // yaw goes to settings ry
public TileEntityModelSettings getSettings()
public static AbstractMorph getDefaultMorph()
public void setMorph(AbstractMorph morph)   // morph.set(morph); markDirty()
public void createEntity(World world)   public void updateEntity()
public NBTTagCompound getUpdateTag()   public SPacketUpdateTileEntity getUpdatePacket()   // full NBT
public void copyData(TileEntityModel model, boolean merge)   // settings.copy + morph set/setDirect + updateEntity + markDirty
public NBTTagCompound writeToNBT(NBTTagCompound compound)   public void readFromNBT(NBTTagCompound compound)
public void fromBytes(ByteBuf buf)   public void toBytes(ByteBuf buf)
```

Tile NBT = vanilla keys + `Morph` (compound) + the `TileEntityModelSettings` keys (`BB/common/tileentity/TileEntityModelSettings.java:24-83`). A settings key is written only when its value differs from the default; booleans are written as int 0/1 and read from any numeric tag (`ML/config/values/ValueBoolean.java:69-88`). Keys, types, defaults and accessors below are read from the source; the "Meaning" column is **(inferred)** from the names for `Global`, `RenderLast`, `RenderAlways`, `Hitbox`, `Shadow` and `Scale`.

| NBT key | Setter / getter | Type | Default | Meaning |
|---|---|---|---|---|
| `Enabled` | `setEnabled` / `isEnabled` | boolean | true | render on/off (also `/modelblock property`) |
| `Order` | `setOrder` / `getOrder` | byte = ordinal of `MatrixUtils.RotationOrder` (`XYZ, XZY, YXZ, YZX, ZXY, ZYX`) | `ZYX` (5) | rotation order |
| `Yaw`, `Pitch`, `Body` | `setRotateYawHead`, `setRotatePitch`, `setRotateBody` | float | 0 | head yaw, head pitch, body yaw of the dummy entity |
| `ShiftX`, `ShiftY`, `ShiftZ` | `setX`, `setY`, `setZ` | float | 0 | translation in blocks from the block's bottom centre |
| `RotateX`, `RotateY`, `RotateZ` | `setRx`, `setRy`, `setRz` | float (degrees) | 0 | |
| `Scale` | `setUniform` / `isUniform` | boolean | false | uniform scale flag (then `sx` is used for all axes **(inferred from the name)**) |
| `ScaleX`, `ScaleY`, `ScaleZ` | `setSx`, `setSy`, `setSz` | float | 1 | |
| `Shadow` | `setShadow` | boolean | true | |
| `Global` | `setGlobal` | boolean | false | render regardless of chunk visibility |
| `Items` | `setSlots(ItemStack[])`, `setSlot(ItemStack, int)` | list of 6 item compounds | empty | index = `EntityEquipmentSlot.values()` order: 0 mainhand, 1 offhand, 2 feet, 3 legs, 4 chest, 5 head |
| `LightValue` | `setLightValue` | int | 0 | must match the block's `light` state |
| `RenderLast` | `setRenderLast` | boolean | false | |
| `RenderAlways` | `setRenderAlways` | boolean | false | |
| `Hitbox` | `setEnableBlockHitbox` | boolean | false | |
| `ExcludeResetPlayback` | `setExcludeResetPlayback` | boolean | false | |

Changing from server code and syncing: mutate the tile (`setMorph`, `getSettings().setX(...)`), `markDirty()`, then either `Dispatcher.sendToAllAround(new PacketModifyModelBlock(pos, tile, true), new NetworkRegistry.TargetPoint(dim, x, y, z, 64))` (what `/modelblock morph` does; third argument `merge = true` animates the morph change) or the vanilla `world.notifyBlockUpdate(pos, state, state, 3)` (sends `getUpdatePacket`, full NBT). `PacketModifyModelBlock(BlockPos pos, TileEntityModel model)` and `(pos, model, boolean merge)` are in `BB/network/common/PacketModifyModelBlock.java`. The client-to-server handler additionally does `world.setBlockState(pos, state.withProperty(BlockModel.LIGHT, settings.getLightValue()), 2)`.

`/setblock x y z blockbuster:model 0 replace {Morph:{Name:"blockbuster.alex"},ShiftY:1.0f,RotateY:90.0f,ScaleX:2.0f,ScaleY:2.0f,ScaleZ:2.0f,Scale:1}` also works because the NBT goes through `readFromNBT`.

### A.7 Commands

Server commands (permission level in brackets; the sub-command syntax strings are the mod's own `getSyntax()` values, extracted by script; full table in Appendix C.1).

| Command | Player sender required? |
|---|---|
| `/scene <play\|toggle\|stop\|loop> <name> [flag]` [2] | no (uses `sender.getEntityWorld()`); `loop` needs the flag (`true`/`false`) and saves the scene |
| `/action record <filename> [scene]` [2] | **yes** (`getCommandSenderAsPlayer`) |
| `/action append <filename> <offset> [scene]` | **yes** |
| `/action stop`, `/action cancel`, `/action clear`, `/action request <filename>` | **yes** |
| `/action play <filename> [invincibility] [morph_nbt]` | no; spawns an actor at the record's first frame in the sender's world |
| `/record add <filename> <tick> <action_type> [data_tag]` [2] | no; marks the record dirty (not saved immediately) |
| `/record apply <target> <source> <properties> [relative] [from] [to]` | no |
| `/record calculate_body_yaw <filename>`, `/record remove_body_yaw <filename>` | no |
| `/record camera <filename> <camera_profile> [x] [y] [z]` | no; needs Aperture; reads the **server** profile, one frame per tick, saves the record |
| `/record clean <filename> <property> [value] [from] [to]` | no |
| `/record create <filename> <duration> [x] [y] [z] [yaw] [pitch]` | no; position defaults to the sender's position, rotation to the player's (0 for non-players); creates `duration + 1` identical frames and saves |
| `/record cut <filename> <before> <after>` | no |
| `/record delete <filename> [force]` | **yes** |
| `/record dupe <filename> <new_filename> [overwrite]` | no |
| `/record erase <filename> <count> <from>` | no |
| `/record fade <filename> <fade_out>` | no |
| `/record fill <filename> <count> [tick]` | no |
| `/record flip <filename> <axis:X\|Z> <coordinate> [center]` | no |
| `/record get <filename> <tick>`, `/record info <filename>`, `/record search <filename> <action_type> [limit] [output_tags]` | no |
| `/record merge <source> <destination> [morph_only]` | no |
| `/record origin <filename> [rotation] [x] [y] [z]` | no (uses sender position when x y z are omitted) |
| `/record process <filename> <property> <from> <to> <math>` | no; variables `initial value tick from to factor` |
| `/record prolong <filename> [post_delay] [pre_delay]` | no |
| `/record remove <filename> <tick> [index] [force]`, `/record remove_all <filename> [force]` | **yes** |
| `/record rename <filename> <new_filename>`, `/record restore <filename> <iteration>`, `/record reverse <filename>` | no |
| `/record tp <filename> [tick]` | **yes** |
| `/modelblock morph <x> <y> <z> [morph_nbt]` [2] | no (sender world); no NBT = remove morph; syncs within 64 blocks |
| `/modelblock property <x> <y> <z> <property:enabled> <value>` | no |
| `/damage <entity> <amount>` [2] | no; negative amount heals |
| `/on_head` [2] | **yes**; copies the main-hand item to the head slot |
| `/spectate <player> <entity>` | no; puts the player in spectator mode and `setSpectatingEntity` |
| `/mount <target> [destination]` | no; no destination = dismount |

Client commands: `/model clear [path]`, `/model clear_structures`, `/model combine <paths...>`, `/model convert <steve|fred> <skin>`, `/model export <entity_name> [entity_tag]`, `/model export_obj <model_name> [pose]`, `/model reload [force]`, `/model report`, `/item_nbt <give_command>`.

Record frame property names accepted by `/record clean|process|apply` are defined in `BB/commands/record/SubCommandRecordClean.java` (not transcribed here).

### A.8 Blockbuster morphs

All morphs are Metamorph `AbstractMorph`s created with `MorphManager.INSTANCE.morphFromNBT(tag)`; the `Name` key picks the class (`BBP/BlockbusterFactory.java:49-110`): the part after the first `.` is compared with `image`, `sequencer`, `record`, `structure`, `particle`, `snowstorm`, `tracker`, `light`, `betterLights`; **anything else is a custom model** `blockbuster.<model key>`. `hasMorph` accepts any name starting with `blockbuster.` plus the bare names `sequencer`, `structure`, `particle`, `snowstorm`, `tracker`, `light`, `betterLights`. Base keys of every morph (`Name`, `Settings`, `ForcedSettings`, `DisplayName`, `Favorite`, `Keybind`, `Hitbox`) are in C.2. Verbatim `toNBT`/`fromNBT` bodies: Appendix B.2.

| `Name` | Class (`mchorse.blockbuster_pack.morphs.`) | Own NBT keys |
|---|---|---|
| `blockbuster.<model>` e.g. `blockbuster.fred`, `blockbuster.alex`, `blockbuster.steve`, `blockbuster.fred_3d`, `blockbuster.eyes/3.1` | `CustomMorph` | `Skin` (resource location: string, or McLib multi-texture compound, via `RLUtils`), `Pose` (string, a key of `Model.poses`; the built-in `fred` model has `standing`, `sneaking`, `flying`, `riding`, `sleeping`, `sitting`, `lying`, `dabbing`, `t_pose`), `Sneak` (boolean: use the pose only while sneaking), `Scale` (float, default 1), `ScaleGUI` (float), `Keying` (boolean, green-screen friendly rendering), `CustomPose` (compound: `Size` float list of 3, `Poses` compound limb name → transform, `Shapes` list of `{Name, Value, Relative}`), `Materials` (compound: OBJ material name → resource location), `BodyParts` (list, see C.4), `Animation` (compound, see below) |
| `blockbuster.image` | `ImageMorph` | `Texture` (resource location), `Shaded`, `Lighting`, `Billboard`, `RemoveParentSpace` (booleans), `FacingMode` (string id of `RenderingUtils.Facing`), `Left`, `Right`, `Top`, `Bottom` (int crop), `ResizeCrop` (boolean), `Color` (int ARGB), `OffsetX`, `OffsetY`, `Rotation` (float), `Pose` (transform compound `P`/`S`/`R`), `Keying`, `Thickness` (extrusion), `Shadow` (booleans), `Animation`; legacy `Scale` (float) is read into the pose |
| `blockbuster.sequencer` | `SequencerMorph` | `Reverse`, `Random`, `TrulyRandom` (booleans), `Loop` (int), `Offset` (float list of 3), `OffsetCount` (int), `KeepProgress` (boolean), `IgnoreAnimationLengthUI` (boolean, 2.7.2 only), `List` (list of entries: `Morph` compound, `Duration` float ticks, `Random` float, `SetDuration` boolean, `EndPoint` boolean) |
| `blockbuster.record` | `RecordMorph` | `Initial` (morph compound), `Record` (string, record file name), `Loop` (boolean, default true), `RandomDelay` (int) |
| `blockbuster.structure` | `StructureMorph` | `Structure` (string: structure file name in `<world>/structures/`), `Pose` (transform), `Animation`, `Biome` (string resource location), `Lighting` (boolean, default true), `AnchorX`, `AnchorY`, `AnchorZ` (float) |
| `blockbuster.particle` | `ParticleMorph` | `Mode` (string: `vanilla` or `morph`), `Frequency` (int, 2), `Duration` (int, -1), `Delay` (int), `Cap` (int, 2500), `Type` (vanilla particle name), `X`, `Y`, `Z`, `DX`, `DY`, `DZ`, `Speed` (double), `Count` (int, 10), `LocalRotation` (boolean), `Args` (int array), `Morph` (compound), `Movement` (string id), `Yaw`, `Pitch`, `Sequencer`, `Random` (booleans), `Fade` (int, 10), `Life` (int, 50), `Max` (int, 25) |
| `blockbuster.snowstorm` | `SnowstormMorph` | `Scheme` (string: Snowstorm/Bedrock particle effect name in `config/blockbuster/models/particles/`, built-in e.g. `default_rain`), `Vars` (compound: variable name → MoLang expression string) |
| `blockbuster.light` | `LightMorph` | `LightValue` (int, default 15), `Animation`; `toNBT` also writes a random `UUID` string |
| `blockbuster.betterLights` | `BetterLightsMorph` | `EnableAlways` (boolean), `Animation`, plus the BetterLights value keys (only meaningful with the BetterLights mod) |
| `blockbuster.tracker` | `TrackerMorph` | `Tracker` (compound: `Id` = `aperture_tracker` (`MorphTracker`, extra key `CombineTracking` boolean) or `apcam` (`ApertureCamera`); `Name` string), `Hidden` (boolean) |

Shared pieces:

- `Animation` compound (`MM/api/morphs/utils/Animation.java:87-106`): `Animates` (boolean: interpolate from the previous morph when a morph action or sequencer changes it), `Ignored` (boolean), `Duration` (int ticks, default 10), `Interp` (int = ordinal of `mchorse.mclib.utils.Interpolation`; 0 = `LINEAR`, then `QUAD_IN, QUAD_OUT, QUAD_INOUT, CUBIC_IN, CUBIC_OUT, CUBIC_INOUT, EXP_IN, EXP_OUT, EXP_INOUT, BACK_*, ELASTIC_*, BOUNCE_*, SINE_*, QUART_*, QUINT_*, CIRCLE_*` in that order).
- Limb / pose transform compound (`BB/api/ModelTransform.java:119-136`, extended by `CustomMorph.LimbProperties`): `P` (float list translate), `S` (float list scale), `R` (float list rotate, degrees), plus for custom-pose limbs `F` (boolean fixed), `G` (float glow), `C` (int colour RGBA), `AB` (boolean absolute brightness). Only non-default values are written.
- Animated acting without new recordings: put a `morph` action at tick T with the same model and a different `Pose`/`CustomPose` and `Animation:{Animates:1b,Duration:N}`; the actor blends over N ticks.

Models and skins on disk:

- Model folders (`BB/api/ModelPack.java:108-124`): `<game dir>/config/blockbuster/models/`, the optional `Blockbuster.modelFolderPath`, and `<world save>/blockbuster/models/`. A model key is the folder path relative to the root (e.g. `mymodel` or `pack/mymodel`), containing `model.json` (and/or `.obj`, `.vox`). Built-ins always available: `alex`, `alex_3d`, `steve`, `steve_3d`, `fred`, `fred_3d`, `empty`, `cape`, `eyes/3.0`, `eyes/3.0_1px`, `eyes/3.1`, `eyes/3.1_simple`, `eyes/alex`, `eyes/steve`, `eyes/fred`, `eyes/head`, `eyes/head_3d`, `mchorse/head`.
- Skins: `config/blockbuster/models/<model>/skins/<file>.png`, addressed as resource location `b.a:<model>/skins/<file>.png` (domain `b.a`, `BB/utils/mclib/BlockbusterResourceTransformer.java:10`). Jar textures use normal locations, e.g. `blockbuster:textures/entity/mchorse/skin.png`. `http`/`https` URLs are also accepted as domains by `ActorsPack`. `Model.skins` may redirect to another model's skin folder; `Model.defaultTexture` is used when `Skin` is absent.
- Enumerate models, **both sides**: `Blockbuster.proxy.models.models.keySet()` (loaded `Model` objects: `poses.keySet()`, `limbs.keySet()`, `shapes`, `defaultTexture`, `skins`) and `Blockbuster.proxy.pack.models.keySet()`; reload with `Blockbuster.proxy.loadModels(force)`. As morphs: `Blockbuster.proxy.factory.section.models` (`Map<String, MorphCategory>`), `.extra`, `.structures`.
- Enumerate skins, **server side**: list the `skins` folders under `Blockbuster.proxy.pack.folders` yourself. **Client side**: `mchorse.blockbuster.ClientProxy.tree.getByPath("<model>/skins", null)` returns a `FolderEntry` whose `getEntries()` contains `FileEntry.resource` (`BBP/BlockbusterSection.java:188-222`).
- Fred/Steve/Alex limb names (from `assets/blockbuster/models/entity/fred.json`): `head`, `outer`, `body`, `bodywear`, `left_arm`, `left_armwear`, `right_arm`, `right_armwear`, `left_leg`, `left_legwear`, `right_leg`, `right_legwear`, `anchor`.
- Structures for `StructureMorph`: vanilla structure-block files in `<world save>/structures/` (`BB/network/server/ServerHandlerStructureRequest.java:46-53`).

### A.9 Integration with Aperture and Minema

`mchorse.blockbuster.aperture.CameraHandler` (`BB/aperture/CameraHandler.java`), all static:

```java
public static int tick = 0;
public static ValueBoolean reload;      // config aperture.reload (true): respawn scene actors when the camera editor opens
public static ValueBoolean actions;     // config aperture.actions (true): replay actions while scrubbing
public static ValueBoolean stopScene;   // config aperture.stop_scene (false)
public static SceneLocation location;   // client: the scene the camera editor is attached to
public static boolean isApertureLoaded()
public static boolean isApertureAndMinemaLoaded()
public static void handlePlaybackItem(EntityPlayer player, NBTTagCompound tag)   // server
public static int getModeFromNBT(NBTTagCompound tag)        // 1 = CameraPlay, 2 = CameraProfile, 0 = none
@SideOnly(Side.CLIENT) public static void openCameraEditor()
@SideOnly(Side.CLIENT) public static void attach(SceneLocation location, List<String> scenes)   // opens GuiPlayback
public static boolean isCameraEditorOpen()
@SideOnly(Side.CLIENT) public static float getRoll()  getRoll(float partialTicks)  setRoll(float prev, float roll)  resetRoll()
@SideOnly(Side.CLIENT) public static int getOffset()
@SideOnly(Side.CLIENT) public static void updatePlayerPosition()  attachOutside()  detachOutside()
@SideOnly(Side.CLIENT) public static SceneLocation get()     // playback item in the main hand with tag "Scene", else `location`
public static boolean canSync()                              // get() != null
```

- It registers the camera modifier `"tracker"` (`mchorse.blockbuster.aperture.camera.modifiers.TrackerModifier extends EntityModifier`, JSON keys `selector`, `offset`, `yaw`, `pitch`, `roll`, `relative` (default true), `main_cam` (default true), `look_at`) and listens on Aperture's `ClientProxy.EVENT_BUS`:
  - `CameraEditorEvent.Scrubbed` → `PacketSceneGoto(location, position, CameraHandler.actions.get())`
  - `CameraEditorEvent.Playback` → `PacketScenePlay(location, play ? PLAY : PAUSE, position)`
  - `CameraEditorEvent.Rewind` → `PacketScenePlay(location, RESTART, position)` and removes the client copies of that scene's actors
  - opening the camera editor (`GuiOpenEvent`) with a location → `PacketScenePlay(location, START, tick)` when `reload` is on, plus `PacketRequestLength` and `PacketSceneRequestCast`
- So **a scene is played in sync with a camera profile by the camera editor**: the editor's play / pause / scrub / rewind (and its Minema record button) drive the attached scene through those packets. To attach from client code set `CameraHandler.location = new SceneLocation("sceneName")`; the player must be op.
- Playback button item (`blockbuster:playback`, `BB/common/item/ItemPlayback.java:80-117`): stack NBT `Scene` (string), `CameraProfile` (string resource location, e.g. `server:shot1` or `client:shot1`) or `CameraPlay` (any tag). On right click (server): `if (CommonProxy.scenes.toggle(scene, world)) CameraHandler.handlePlaybackItem(player, tag)` → `CameraAPI.playCurrentProfile(player)` or `CameraAPI.playCameraProfile(player, RLUtils.create(profile))`. This is the non-GUI "scene + camera together" path; from server code the equivalent is `scene.startPlayback(0)` followed by `CameraAPI.playCameraProfile(player, ...)` (the camera then starts a few ticks later, after the packet round trip).
- `/record camera` converts a server camera profile into a player recording (first-person actor that follows the camera).
- `Frame.roll` + `CameraHandler.getRoll()` record and replay Aperture's camera roll for first-person playback.
- Minema: Blockbuster only checks availability (`isApertureAndMinemaLoaded`) and provides the tracker morph (`aperture_tracker`, exports After-Effects tracking data through Aperture's `CameraExporter` while Minema records). There is no direct "start Minema with scene" API in Blockbuster.

### A.10 Audio, damage control, other filming helpers

- **Audio** (`BB/audio/AudioHandler.java`, `AudioLibrary.java`): a scene's `Audio` names a `.wav` file in the client folder `config/blockbuster/audio/` (`mchorse.blockbuster.ClientProxy.audio`: `getFiles()`, `getFileNames()`, `handleAudio(String audio, AudioState state, int shift, LatencyTimer delay)`). The server only sends state packets (`PacketAudio`) with `AudioState` (`REWIND, PAUSE, PAUSE_SET, RESUME, RESUME_SET, SET, STOP`) and the tick; `AudioShift` is in ticks. Audio is played by the client; it is not muxed into the Minema video (Minema captures frames only), so add the wav in post.
- **Damage control** (`BB/recording/capturing/DamageControlManager.java`, `DamageControl.java`): `addDamageControl(Object object, EntityLivingBase player)`, `restoreDamageControl(Object object, World world)`, `addEntity(Entity)`, `addBlock(BlockPos pos, IBlockState oldState, World worldIn)`. While a scene plays or a player records (and `Blockbuster.damageControl` is on), block changes within `damageControlDistance` (64) blocks of the first actor and spawned entities are remembered and restored / removed on stop. This is what makes block-breaking, placing and explosions in a take repeatable.
- **Model block reset**: with `modelBlockResetOnPlayback`, starting a scene sets `Scene.lastUpdate`; model blocks reset their morph animation (unless `ExcludeResetPlayback`).
- **First-person takes**: a replay with `Target` = player name makes the real player the actor (`RecordPlayer.realPlayer`); inventory, XP and food are restored on stop; `TP` (teleportBack) returns them.
- `/spectate <player> <entity>` attaches a player's view to an actor (first-person through an actor's eyes); `/mount`, `/on_head`, `/damage` as in A.7.
- Green screen: blocks `blockbuster:green`, `blockbuster:dim_green`; config `chromaSky` + `chromaSkyColor`; morph key `Keying`.
- Teleporting a player to a recording: `/record tp <filename> [tick]` (player sender), or `RecordUtils.applyFrameOnEntity(entity, record, tick)`.


---

## B. Aperture 1.8.3

### B.1 Entry points

`mchorse.aperture.Aperture` (`AP/Aperture.java`), `@Mod(modid = "aperture")`: `MOD_ID = "aperture"`, `@Mod.Instance public static Aperture instance`, `@SidedProxy public static CommonProxy proxy`, `public static Logger LOGGER`, `public static L10n l10n`. Server command registered in `serverLoad`: `/aperture`. Config values (McLib values, `.get()`), with the defaults read from `onConfigRegister` (`Aperture.java:126-215`):

| Field | Config key | Default | Effect |
|---|---|---|---|
| `opCameraEditor` | op access `camera_editor` | true | camera editor requires op on servers |
| `duration` | `general.duration` | 30 | default fixture duration |
| `spectator` | `general.spectator` | true | `CameraRunner.start` sends `/gamemode 3` unless outside mode is on or the player already is a spectator; the old game mode is restored on stop |
| `commandName` | `general.command_name` | `"camera"` | name of the client command |
| `debugTicks` | `general.debug_ticks` | false | logs camera ticks |
| `profileAutoSave` | `general.auto_save` | true | dirty profiles are saved on `CameraControl.reset()` |
| `essentialsTeleport` | `general.essentials_tp` | false | use `/minecraft:tp` for multiplayer camera jumps |
| `outside` | `outside.enabled` | false | "outside mode": the camera is a separate client entity (`CameraOutside.camera`), the player body stays where it is |
| `outsideHidePlayer` | `outside.hide_player` | false | |
| `outsideSky` | `outside.sky` | true | |
| `editorSync` | `editor.sync` | false | |
| others | | | `stepFactor`, `rotateFactor`, `profileRender`, `editorLoop`, `editorOverlay`, `editorOverlayRL`, `editorF1Tooltip`, `editorDisplayPosition`, `editorGuidesColor`, `editorRuleOfThirds`, `editorCenterLines`, `editorCrosshair`, `editorLetterbox`, `editorLetterboxAspect`, `editorHideChat`, `editorSeconds`, `editorAutoSave`, `flight*`, `smooth*`, `rollFriction`, `rollFactor`, `fovFriction`, `fovFactor`, `minemaDefaultProfileName`, `optifineShaderOptionCurve` |

`mchorse.aperture.CommonProxy` (`AP/CommonProxy.java:45-71`), both sides. `preLoad` registers the network dispatcher, the `ICamera` player capability, and the **fixture and modifier type names used in JSON**:

- Fixtures (`FixtureRegistry.register(name, class)`): `"idle"` `IdleFixture`, `"dolly"` `DollyFixture`, `"circular"` `CircularFixture`, `"path"` `PathFixture`, `"keyframe"` `KeyframeFixture`, `"null"` `NullFixture`, `"manual"` `ManualFixture`.
- Modifiers (`ModifierRegistry.register`): `"angle"`, `"translate"`, `"shake"`, `"drag"`, `"look"`, `"follow"`, `"orbit"`, `"math"`, `"remapper"`, `"dolly_zoom"`; Blockbuster adds `"tracker"`.

`mchorse.aperture.ClientProxy extends CommonProxy` (`@SideOnly(Side.CLIENT)`, `AP/ClientProxy.java`):

```java
public static boolean server = false;                 // true once the server announced Aperture (PacketAperture)
public static CameraRenderer renderer;
public static CameraControl control = new CameraControl();
public static CameraRunner runner;                    // created in preLoad
public static CurveManager curveManager;
public static KeyboardHandler keys;
public static EventBus EVENT_BUS = new EventBus();    // CameraEditorEvent.* are posted here (NOT on MinecraftForge.EVENT_BUS)
public static File config;                            // <game dir>/config/aperture
public static File cameras;                           // <game dir>/config/aperture/cameras
public static GuiCameraEditor cameraEditor;           // lazily created
public static GuiCameraEditor getCameraEditor()       // creates new GuiCameraEditor(mc, runner) on first use
public static GuiCameraEditor openCameraEditor()      // updateCameraEditor(player) + displayGuiScreen
public static File getClientCameras()                 // per-world/per-server client folder, see B.5
public static boolean canUseCameraEditor()            // singleplayer || opCameraEditor || op
```

Client commands (`ClientCommandHandler`): `/camera ...` (name from `Aperture.commandName`), `/load_chunks`.

### B.2 `mchorse.aperture.camera.CameraProfile extends StructureBase` (`AP/camera/CameraProfile.java`)

```java
public final ValueCurves curves = new ValueCurves("curves");            // JSON key "curves"
public final ValueModifiers modifiers = new ValueModifiers("modifiers");// global modifiers, JSON key "modifiers"
public final ValueFixtures fixtures = new ValueFixtures("fixtures");    // JSON key "fixtures"
protected AbstractDestination destination;      // getDestination()/setDestination(AbstractDestination) (setter marks dirty)
public boolean dirty;
public boolean exists = true;
public UndoManager<CameraProfile> undoManager;

public CameraProfile(AbstractDestination destination)     // null is allowed (used by the JSON reader)
public long getDuration()                                 // sum of fixture durations, in ticks
public void initiate()                                    // fixture.initiate() for all (sorts keyframes, builds caches)
public void dirty()   public void setDirty(boolean dirty) // posts CameraProfileChangedEvent on MinecraftForge.EVENT_BUS
public long calculateOffset(AbstractFixture target)       // start tick of a fixture
public long calculateOffset(long tick, boolean next)
public AbstractFixture atTick(long tick)
public int size()   public AbstractFixture get(int index)   public boolean has(int index)
public void add(AbstractFixture fixture)                  // fixtures.add + dirty()
public void add(AbstractFixture fixture, int index)
public void remove(int index)
@SideOnly(Side.CLIENT) public void applyCurves(long progress, float partialTick)
public void applyProfile(long progress, float partialTick, Position position)
public void applyProfile(long progress, float partialTick, float previewPartialTick, Position position)
public void applyProfile(long progress, float partialTick, Position position, boolean modifiers)
public void applyProfile(long progress, float partialTick, float previewPartialTick, Position position, boolean modifiers, AbstractModifier target)
public void save()                                        // destination.save(this); client-side only (see B.5)
public CameraProfile copy()   public void copyFrom(CameraProfile profile)
// inherited from StructureBase (AP/camera/data/StructureBase.java):
public Collection<Value> getProperties()   public Value getProperty(String name)   public void copy(StructureBase base)
public void fromJSON(JsonObject object)    public void toJSON(JsonObject object)
public void fromBytes(ByteBuf buffer)      public void toBytes(ByteBuf buffer)
```

`applyProfile(progress, partialTick, previewPartialTick, position, modifiers, target)` (`CameraProfile.java:304-341`): finds the fixture containing absolute tick `progress` (past the end it uses the last fixture at its full duration; an empty profile leaves `position` untouched), calls `fixture.applyFixture(localTick, partialTick, previewPartialTick, this, position)`, then, when `modifiers` is true, the fixture's modifiers followed by the profile's global modifiers. It **fills all of `position`**: `position.point.x/y/z` (camera = eye position) and `position.angle.yaw/pitch/roll/fov`. Fixtures that do not define roll/fov leave the incoming values, so pass a `Position` whose angle has the wanted defaults (`new Position()` has fov 70, roll 0). `target` = stop before this modifier (editor use; pass `null`).

### B.3 Data classes and JSON primitives

`mchorse.aperture.camera.data.Position` (`AP/camera/data/Position.java`): `public Point point; public Angle angle;` constructors `Position()`, `Position(Point, Angle)`, `Position(float x, float y, float z, float yaw, float pitch)`, `Position(float x, float y, float z, float yaw, float pitch, float roll, float fov)`, `Position(EntityPlayer)`; `set(Position)`, `set(EntityPlayer)`, `copy(Position)`, `apply(EntityPlayer)`, `interpolate(Position, float factor)`, `fromJSON(JsonObject)`, `toJSON()`, `copy()`. JSON: `{"point": {...}, "angle": {...}}`; `fromJSON` ignores the element unless **both** keys are objects.

`Point` (`double x, y, z`; `Point(double, double, double)`): JSON `{"x": 0.0, "y": 64.0, "z": 0.0}`; all three keys required.

`Angle` (`float yaw, pitch, roll; float fov = 70`; `Angle(float yaw, float pitch)`, `Angle(float yaw, float pitch, float roll, float fov)`, `static Angle angle(Point a, Point b)`, `static Angle angle(double dx, double dy, double dz)`): JSON `{"yaw": 0.0, "pitch": 0.0, "roll": 0.0, "fov": 70.0}`; **all four keys required** (a missing key throws inside the loader and the rest of that fixture is silently skipped).

Keyframe channel (`ML/utils/keyframes/KeyframeChannel.java`, `Keyframe.java`): JSON array of `{"tick": long, "value": double, "interp": "<KeyframeInterpolation name>", "easing": "<KeyframeEasing name>", "rx": float, "ry": float, "lx": float, "ly": float}`; **all eight keys required**. `interp` ∈ `CONST, LINEAR, QUAD, CUBIC, HERMITE, EXP, BEZIER, BACK, ELASTIC, BOUNCE, SINE, QUART, QUINT, CIRCLE`; `easing` ∈ `IN, OUT, INOUT` (enum constant names; parsed with `valueOf`). `rx/ry/lx/ly` are the Bezier handles (defaults `rx = 5, ry = 0, lx = 5, ly = 0`). A channel may also be given as `{"keyframes": [...]}`. Java: `KeyframeChannel.insert(long tick, double value)` returns the index, `get(int)`, `getKeyframes()`, `interpolate(float ticks)`, `sort()`, `isEmpty()`; `Keyframe.setInterpolation(KeyframeInterpolation)`, `setInterpolation(KeyframeInterpolation, KeyframeEasing)`, `setEasing`, public fields `tick, value, interp, easing, rx, ry, lx, ly`.

Two different interpolation enums appear in JSON:

- `mchorse.aperture.camera.data.InterpolationType` (path fixtures; serialized by its **lower-case `name`**): `linear`, `cubic`, `hermite`, `quad_in`, `quad_out`, `quad_inout`, `cubic_in`, `cubic_out`, `cubic_inout`, `exp_in`, `exp_out`, `exp_inout`, `back_in`, `back_out`, `back_inout`, `elastic_in`, `elastic_out`, `elastic_inout`, `bounce_in`, `bounce_out`, `bounce_inout`, `circular`. Unknown strings keep the default (`hermite`).
- `mchorse.mclib.utils.Interpolation` (dolly fixture `interp`, envelope `interpolation`; serialized by the **upper-case enum constant**, parsed with `Interpolation.valueOf`, an unknown string throws): `LINEAR`, `QUAD_IN`, `QUAD_OUT`, `QUAD_INOUT`, `CUBIC_IN`, `CUBIC_OUT`, `CUBIC_INOUT`, `EXP_IN`, `EXP_OUT`, `EXP_INOUT`, `BACK_IN`, `BACK_OUT`, `BACK_INOUT`, `ELASTIC_IN`, `ELASTIC_OUT`, `ELASTIC_INOUT`, `BOUNCE_IN`, `BOUNCE_OUT`, `BOUNCE_INOUT`, `SINE_IN`, `SINE_OUT`, `SINE_INOUT`, `QUART_IN`, `QUART_OUT`, `QUART_INOUT`, `QUINT_IN`, `QUINT_OUT`, `QUINT_INOUT`, `CIRCLE_IN`, `CIRCLE_OUT`, `CIRCLE_INOUT`.

Generic rule (`StructureBase.fromJSON`, `ML/config/values/Value.java:231-300`): every registered value is read only when its key is present, so omitted keys keep their defaults; numbers and booleans are plain JSON primitives.

### B.4 Fixtures

`mchorse.aperture.camera.fixtures.AbstractFixture extends StructureBase` (`AP/camera/fixtures/AbstractFixture.java`). Common values (JSON keys): `name` (string, `""`), `color` (int, 0), `duration` (long ticks, default 1, minimum 1), `modifiers` (array of modifier objects). Methods: `AbstractFixture(long duration)`, `initiate()`, `setDuration(long)`, `getDuration()`, `fromPlayer(EntityPlayer)`, `applyFixture(long ticks, float partialTick, CameraProfile profile, Position pos)`, `abstract applyFixture(long ticks, float partialTick, float previewPartialTick, CameraProfile profile, Position pos)`, `applyFixture(double range, float partialTick, CameraProfile, Position)`, `applyLast(CameraProfile, Position)`, `copy()`, `abstract create(long duration)`, `copyByReplacing(AbstractFixture from)`, `breakDown(long offset)`.

Serialization entry points (`AP/camera/json/FixtureSerializer.java`): `FixtureSerializer.toJSON(AbstractFixture)` writes `"type"` then every registered value; `FixtureSerializer.fromJSON(JsonObject)` instantiates by `"type"` through the `(long)` constructor and calls `fixture.fromJSON(object)`; exceptions are swallowed (the fixture keeps what was read so far). Unknown `type` → the entry is dropped. Legacy path keys `perPointDuration` / `useFactor` are converted on load.

| `type` | Class | Own JSON keys (Java field of the same name) | Behaviour (from `applyFixture`) |
|---|---|---|---|
| `idle` | `IdleFixture` | `position` (Position) | static camera |
| `dolly` | `DollyFixture extends IdleFixture` | `position`, `distance` (float, 0.1), `interp` (`Interpolation` constant, `LINEAR`), `yaw` (float), `pitch` (float) | moves from `position.point` by `distance` blocks along the direction given by `yaw`/`pitch`, eased by `interp`; angle stays `position.angle` |
| `circular` | `CircularFixture` | `start` (Point: the **centre**), `offset` (float degrees, 0), `distance` (float radius, 5), `circles` (float degrees travelled, 360), `pitch` (float, 0) | orbits the centre at `y = start.y`, always looking at it; sets roll 0, fov 70 |
| `path` | `PathFixture` | `points` (array of Position), `interpolation` (`InterpolationType` name, position; default `hermite`), `interpolationAngle` (same, angles), `useSpeed` (boolean, false), `speed` (keyframe channel), `circularAutoCenter` (boolean, true), `circularX` (double), `circularZ` (double) | spline through the points over the fixture duration (points evenly spaced in time unless `useSpeed`) **(time distribution inferred)** |
| `keyframe` | `KeyframeFixture` | `x`, `y`, `z`, `yaw`, `pitch`, `roll`, `fov`, `distance` (keyframe channels; `channels` array holds them in this order) | each non-empty channel is evaluated at the fixture-local tick; `distance` pushes the camera back along its view direction (value + 0.05) |
| `null` | `NullFixture` | `previous` (boolean, false) | holds the first frame of the next fixture, or the last frame of the previous one when `previous` is true |
| `manual` | `ManualFixture` | `speed` (float, 1), `shift` (int, 0), `frames` (array per tick of arrays of render frames `[x, y, z, yaw, pitch, roll, fov, pt]`) | replays a hand-recorded camera move |

Java: all value fields are `public final` and typed as in Appendix B.4 (`ValuePosition position`, `ValuePositions points`, `ValueKeyframeChannel x`, `ValueFloat distance`, …). Accessors: `ValuePosition.get()/set(Position)`, `ValuePositions.add(Position)/get(int)/size()/set(List<Position>)`, `ValueKeyframeChannel.get()` (the `KeyframeChannel`), `ValueFloat/ValueInt/ValueLong/ValueBoolean/ValueString/ValueDouble.get()/set(T)`, `ValueInterpolationType.get()/set(InterpolationType)`, `ValueInterpolation.get()/set(Interpolation)`, `ValuePoint.get()/set(Point)`, `ValueAngle.get()/set(Angle)`, `ValueModifiers.add(AbstractModifier)/add(int, AbstractModifier)/remove(int)/get(int)/size()`, `ValueFixtures.add(AbstractFixture)/add(int, AbstractFixture)/remove(int)/get(int)/size()/indexOf(AbstractFixture)`.

### B.5 Modifiers and envelopes

`mchorse.aperture.camera.modifiers.AbstractModifier extends StructureBase` (`AP/camera/modifiers/AbstractModifier.java`): common JSON keys `enabled` (boolean, true) and `envelope` (object). `abstract void modify(long ticks, long offset, AbstractFixture fixture, float partialTick, float previewPartialTick, CameraProfile profile, Position pos)`; `static boolean applyModifiers(CameraProfile profile, AbstractFixture fixture, long ticks, long offset, float partialTick, float previewPartialTick, AbstractModifier target, Position pos)`: each enabled modifier computes a modified copy and the result is blended into `pos` by the envelope factor (`pos.interpolate(temporary, factor)`). Serialization: `AP/camera/json/ModifierSerializer.java` (`"type"` + values; a modifier that throws while loading is **dropped**). Modifiers can sit on a fixture (`fixture.modifiers`, local ticks) or on the profile (`profile.modifiers`, applied after the fixture's).

| `type` | Class | Own JSON keys | Effect |
|---|---|---|---|
| `shake` | `ShakeModifier extends ComponentModifier` | `active` (int bit mask), `shake` (float: period divisor), `shakeAmount` (float) | adds `sin/cos((tick + partial) / shake) * shakeAmount` to the active components; with exactly yaw+pitch active (mask 24) it uses a figure-like swing |
| `math` | `MathModifier extends ComponentModifier` | `active`, `expression` (string, McLib math expression) | replaces each active component with the expression; variables `ticks`, `offset`, `partial`, `duration`, `progress`, `factor`, `velocity`, `value`, `x`, `y`, `z`, `yaw`, `pitch`, `roll`, `fov` (meaning of each **(inferred)** from the names) |
| `drag` | `DragModifier extends ComponentModifier` | `active`, `factor` (float 0..1, 0.5) | smooths the active components towards their target |
| `look` | `LookModifier extends EntityModifier` | `selector`, `offset` (Point), `relative` (boolean), `atBlock` (boolean), `forward` (boolean), `block` (Point) | sets yaw/pitch to look at the entity (average position if several), at the fixed `block` point when `atBlock`, or along the movement direction when `forward`; `offset` is added to the target |
| `follow` | `FollowModifier extends EntityModifier` | `selector`, `offset`, `relative` (boolean) | moves the camera to/with the entity |
| `orbit` | `OrbitModifier extends EntityModifier` | `selector`, `offset`, `yaw` (float), `pitch` (float), `distance` (float), `copy` (boolean: copy the entity's rotation) | puts the camera on a sphere around the first matched entity, looking at it |
| `translate` | `TranslateModifier` | `translate` (Point) | adds to the position |
| `angle` | `AngleModifier` | `angle` (Angle: yaw, pitch, roll, fov) | adds to the angle |
| `remapper` | `RemapperModifier` | `keyframes` (boolean), `channel` (keyframe channel), `expression` (string; variables `ticks`, `offset`, `partial`, `duration`, `progress`, `factor`) | re-times the fixture (time remapping) |
| `dolly_zoom` | `DollyZoomModifier` | `focus` (float) | dolly zoom (vertigo) effect |
| `tracker` (Blockbuster) | `mchorse.blockbuster.aperture.camera.modifiers.TrackerModifier extends EntityModifier` | `selector`, `offset`, `yaw`, `pitch`, `roll`, `relative`, `main_cam`, `look_at` | attaches the camera to a Blockbuster tracker morph |

The "Effect" column was read from `modify` for `shake`, `look` and `orbit`; for the other rows it is **(inferred)** from class and key names. The verbatim `modify` bodies of shake, look, orbit, follow, translate, angle and drag are in Appendix B.6.

`ComponentModifier.active` bit numbers (`isActive(bit)`, `AP/camera/modifiers/ShakeModifier.java:34-40`): 0 x, 1 y, 2 z, 3 yaw, 4 pitch, 5 roll, 6 fov (so 7 = position, 24 = yaw+pitch, 127 = all).

`mchorse.aperture.camera.smooth.Envelope extends StructureBase` (JSON object under `envelope`): `enabled` (boolean, false), `relative` (boolean, true), `startX` (float), `startDuration` (float, 10), `endX` (float), `endDuration` (float, 10), `interpolation` (`Interpolation` constant, upper case), `keyframes` (boolean), `channel` (keyframe channel), `visible` (boolean). `Envelope.factorEnabled(duration, tick)` returns 1 when `enabled` is false. Enabled: with `keyframes` the factor is `channel.interpolate(tick)` clamped to 0..1 (0 for an empty channel); otherwise `Interpolations.envelope(tick, startX, startX + startDuration, endDuration, endX)` (fade in from `startX` over `startDuration`, fade out over `endDuration`; `relative` makes the end values count from the end of the fixture) passed through `interpolation` (`AP/camera/smooth/Envelope.java:77-100`, verbatim in Appendix B.6).

**Entity selectors** (`AP/camera/modifiers/EntityModifier.java:57-92`, `AP/utils/EntitySelector.java`): resolved **only on the client** (`FMLCommonHandler.getSide() == Side.CLIENT`), with the client player as command sender, against the client world, re-resolved whenever the cached entities are dead. A selector without `@` becomes `@e[name=<selector>]`. Supported syntax is the vanilla 1.12 one (`@p @a @r @e` with arguments `r rm l lm x y z dx dy dz rx rxm ry rym c m team name type tag score_*`). The client player itself is always excluded. Therefore a scene actor is targeted by its `Replay.name` (name tag), e.g. `"selector": "Bob"` or `"@e[type=blockbuster:actor,name=Bob]"`, and **`applyProfile` evaluated on the server side (or before the actor exists on the client) ignores look/follow/orbit/tracker modifiers** (the modifier returns without changes when no entity is found).

### B.6 Complete example profile

Accepted by `CameraUtils.readProfileFromJSON` (every key below is read by the classes listed above). It is 400 ticks long: 40 idle, 60 dolly, 100 path, 80 circular, 80 keyframe, 20 null, 20 manual. It has a global shake and a look-at on the path fixture.

```json
{
  "curves": {},
  "modifiers": [
    {
      "type": "shake",
      "enabled": true,
      "envelope": {"enabled": false, "relative": true, "startX": 0.0, "startDuration": 10.0, "endX": 0.0, "endDuration": 10.0, "interpolation": "LINEAR", "keyframes": false, "channel": [], "visible": false},
      "active": 24,
      "shake": 6.0,
      "shakeAmount": 0.4
    }
  ],
  "fixtures": [
    {
      "type": "idle", "name": "establishing", "color": 0, "duration": 40, "modifiers": [],
      "position": {"point": {"x": 100.5, "y": 70.0, "z": -20.5}, "angle": {"yaw": 0.0, "pitch": 10.0, "roll": 0.0, "fov": 70.0}}
    },
    {
      "type": "dolly", "name": "push in", "color": 0, "duration": 60, "modifiers": [],
      "position": {"point": {"x": 100.5, "y": 70.0, "z": -20.5}, "angle": {"yaw": 0.0, "pitch": 10.0, "roll": 0.0, "fov": 70.0}},
      "distance": 6.0, "interp": "QUAD_INOUT", "yaw": 0.0, "pitch": 10.0
    },
    {
      "type": "path", "name": "fly by", "color": 0, "duration": 100,
      "modifiers": [
        {"type": "look", "enabled": true, "envelope": {"enabled": false}, "selector": "@e[type=blockbuster:actor,name=Bob]", "offset": {"x": 0.0, "y": 1.6, "z": 0.0}, "relative": false, "atBlock": false, "forward": false, "block": {"x": 0.0, "y": 0.0, "z": 0.0}}
      ],
      "points": [
        {"point": {"x": 100.5, "y": 70.0, "z": -14.5}, "angle": {"yaw": 0.0, "pitch": 10.0, "roll": 0.0, "fov": 70.0}},
        {"point": {"x": 106.0, "y": 72.0, "z": -8.0}, "angle": {"yaw": 45.0, "pitch": 15.0, "roll": 0.0, "fov": 60.0}},
        {"point": {"x": 110.0, "y": 71.0, "z": 0.0}, "angle": {"yaw": 90.0, "pitch": 5.0, "roll": 0.0, "fov": 50.0}}
      ],
      "interpolation": "hermite", "interpolationAngle": "hermite",
      "useSpeed": false, "speed": [], "circularAutoCenter": true, "circularX": 0.0, "circularZ": 0.0
    },
    {
      "type": "circular", "name": "orbit", "color": 0, "duration": 80, "modifiers": [],
      "start": {"x": 104.5, "y": 66.0, "z": 0.5}, "offset": 0.0, "distance": 5.0, "circles": 180.0, "pitch": 15.0
    },
    {
      "type": "keyframe", "name": "crane", "color": 0, "duration": 80, "modifiers": [],
      "x": [{"tick": 0, "value": 104.5, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}],
      "y": [
        {"tick": 0, "value": 66.0, "interp": "QUAD", "easing": "INOUT", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0},
        {"tick": 80, "value": 76.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}
      ],
      "z": [{"tick": 0, "value": -6.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}],
      "yaw": [{"tick": 0, "value": 0.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}],
      "pitch": [
        {"tick": 0, "value": 0.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0},
        {"tick": 80, "value": 45.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}
      ],
      "roll": [{"tick": 0, "value": 0.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}],
      "fov": [
        {"tick": 0, "value": 70.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0},
        {"tick": 80, "value": 40.0, "interp": "LINEAR", "easing": "IN", "rx": 5.0, "ry": 0.0, "lx": 5.0, "ly": 0.0}
      ],
      "distance": []
    },
    {"type": "null", "name": "hold", "color": 0, "duration": 20, "modifiers": [], "previous": true},
    {
      "type": "manual", "name": "handheld", "color": 0, "duration": 20, "modifiers": [], "speed": 1.0, "shift": 0,
      "frames": [
        [[104.5, 76.0, -6.0, 0.0, 45.0, 0.0, 40.0, 0.0], [104.5, 76.0, -6.0, 0.5, 45.0, 0.0, 40.0, 0.5]],
        [[104.5, 76.0, -6.0, 1.0, 45.0, 0.0, 40.0, 0.0]]
      ]
    }
  ]
}
```

Notes: the shortest valid profile is `{"fixtures": [ {"type": "idle", "duration": 40, "position": {"point": {...}, "angle": {...}}} ]}`. What `CameraUtils.toJSON` writes always contains every key. For a "cut" between two shots simply put two fixtures after each other (there is no blending between fixtures). The manual-fixture frame layout (outer list = ticks, inner list = render frames of that tick, last element `pt` = partial tick) is read from `ValueRenderFrames`/`RenderFrame`; how `speed`/`shift` pick frames was not read.

### B.7 Reading, writing and storing profiles

Storage:

- **Server side**: `<world save>/aperture/cameras/<name>.json` (`CameraUtils.cameraFile`, root `DimensionManager.getCurrentSaveRootDirectory()`).
- **Client side**: `<game dir>/config/aperture/cameras/<folder>/<name>.json`, where `<folder>` is the integrated server's world name (single player) or the server IP without port (multiplayer), each with every character outside `[\w\d_\- ]` replaced by `_` (`ClientProxy.getClientCameras()`, `AP/ClientProxy.java:143-167`).
- A profile's identity is a destination; as a `ResourceLocation` the domain is `server` or `client` and the path is the file name: `server:shot1`, `client:shot1`. `AbstractDestination.fromResourceLocation(rl)`: domain `client` → `ClientDestination`, anything else (including the default `minecraft`) → `ServerDestination`.

`mchorse.aperture.camera.CameraUtils` (`AP/camera/CameraUtils.java`), all `public static`, usable on the server thread:

```java
File cameraFile(String filename)                              // server file; creates the folder
String readCameraProfile(String filename) throws Exception    // raw JSON text of a server profile
void writeCameraProfile(String filename, String profile) throws IOException   // raw JSON text to the server file
void sendProfileToPlayer(String filename, EntityPlayerMP player, boolean play, boolean force)
CameraProfile readProfile(String filename) throws Exception   // server file -> CameraProfile(null destination)
CameraProfile readProfileFromJSON(String json) throws Exception
boolean saveCameraProfile(String filename, String profile, EntityPlayerMP player)   // write + error message to player
String toJSON(CameraProfile profile)                          // pretty JSON
boolean renameProfile(String from, String to)
boolean removeProfile(String profile)
float parseAspectRation(String ratio, float old)
```

`mchorse.aperture.camera.CameraAPI` (`AP/camera/CameraAPI.java`):

```java
public static void playCameraProfile(EntityPlayerMP player, ResourceLocation resource)
public static void playCameraProfile(EntityPlayerMP player, AbstractDestination destination)
public static void playCurrentProfile(EntityPlayerMP player)          // PacketCameraState(true): play whatever the client has selected
@SideOnly(Side.CLIENT) public static List<String> getClientProfiles() // names in ClientProxy.getClientCameras()
public static List<String> getServerProfiles()                        // names in <world>/aperture/cameras
```

Destinations (`AP/camera/destination/`): `AbstractDestination` (`getFilename()`, `setFilename(String)`, `static fromResourceLocation(ResourceLocation)`, `@SideOnly(Side.CLIENT) static create(String filename)` → server destination when `ClientProxy.server && OpHelper.isPlayerOp()` else client; abstract `rename(String)`, `save(CameraProfile)`, `load()`, `remove()`, `toResourceLocation()`). **Both implementations are client-side in practice**: `ServerDestination` sends packets *to* the server (`save` → `PacketCameraProfile(filename, profile)`, `load` → `PacketLoadCameraProfile(filename, true)`, `rename`, `remove`); `ClientDestination` reads/writes the client folder and registers the loaded profile in the camera editor (`ClientProxy.getCameraEditor().profiles.addProfile(profile)`). Server code must use `CameraUtils` instead of `profile.save()`.

Network (`AP/network/Dispatcher.java`; `mchorse.aperture.network.Dispatcher.sendTo(IMessage, EntityPlayerMP)`, `sendToServer(IMessage)`, `sendToTracked(Entity, IMessage)`):

| Packet (`mchorse.aperture.network.common.`) | Direction | Handler effect |
|---|---|---|
| `PacketAperture` | S→C | `ClientProxy.server = true` (`AP/network/client/ClientHandlerAperture.java:16`); sent to players of a server that has Aperture **(send time inferred: login)** |
| `PacketCameraProfile(String filename, CameraProfile profile[, boolean play])` | S→C | `profile.setDestination(new ServerDestination(filename))`, add/replace in the editor's profile list and select it, and when `play`: `ClientProxy.runner.start(ClientProxy.control.currentProfile)` |
| same packet | C→S (op) | file name must match McLib `Patterns.FILENAME`; `CameraUtils.saveCameraProfile(filename, CameraUtils.toJSON(profile), player)`; updates the player's `ICamera` capability |
| `PacketCameraState(boolean toPlay)` / `(String filename, boolean toPlay)` | S→C | `toPlay == false` → `ClientProxy.runner.stop()`. `toPlay` with empty filename → start `control.currentProfile`. With a filename: destination = `AbstractDestination.create(filename)`; a client destination is loaded from disk first; then the matching profile from the editor list is started, falling back to `control.currentProfile` |
| `PacketLoadCameraProfile(String filename, boolean force)` | C→S (op) | `CameraUtils.sendProfileToPlayer(filename, player, false, force)` |
| `PacketRequestCameraProfiles` / `PacketCameraProfileList` | C→S / S→C | list of server profiles |
| `PacketRenameCameraProfile`, `PacketRemoveCameraProfile` | both | rename / delete |
| `PacketCameraReset` | C→S | resets the player's `ICamera` capability **(inferred from the name)** |

`CameraUtils.sendProfileToPlayer(filename, player, play, force)`: unless `force`, if the player's capability says the client already holds this profile with a timestamp not older than the file, only `PacketCameraState(filename, true)` is sent (when `play`); otherwise the file is parsed and sent as `PacketCameraProfile(filename, profile, play)`. Missing file → error message `profile.cant_load` to the player.

### B.8 Playback

`mchorse.aperture.camera.CameraRunner` (`@SideOnly(Side.CLIENT)`, `AP/camera/CameraRunner.java`), instance `ClientProxy.runner`:

```java
public long ticks;                     // current profile tick
public CameraOutside outside;          // outside-mode camera entity holder
public float yaw, pitch;               // last applied
public Supplier<Long> duration;        // optional override of the end tick
public boolean skipUpdate = false;
public boolean isRunning()
public Position getPosition()          // last computed position
public void toggle(CameraProfile profile, long ticks)
public void toggle(CameraProfile profile, long ticks, Supplier<Long> duration)
public void start(CameraProfile profile)
public void start(CameraProfile profile, long ticks)
public void start(CameraProfile profile, long start, Supplier<Long> duration)
public void stop()
public void attachOutside()   public void detachOutside()
public void setTick(long ticks)
@SubscribeEvent public void onRenderTick(RenderTickEvent event)
public void setCameraPosition(EntityPlayer player, double x, double y, double z, Angle angle)
@SubscribeEvent public void onPlayerTick(PlayerTickEvent event)
```

Behaviour:

- `start`: ignores a null profile. On the first start it caches game mode, roll, fov and third-person view (`ClientProxy.control.cache()`), sends `/gamemode 3` when `Aperture.spectator` is on and outside mode is off and the player is not already a spectator, registers itself on `MinecraftForge.EVENT_BUS`, and attaches the outside camera when `Aperture.outside` is on. Sets `ticks = start`, `skipUpdate = true` (the first player tick does not advance).
- Every render frame (`RenderTickEvent` START): stops when the profile is gone or `ticks >= duration`; otherwise `profile.applyCurves`, `profile.applyProfile(ticks, renderTickTime, position)`, then `mc.gameSettings.fovSetting = angle.fov`, `ClientProxy.control.roll = angle.roll`, and `setCameraPosition`: the **client player** (or the outside camera entity) is placed with `setLocationAndAngles` / `setPositionAndRotation` at `y - eyeHeight` (camera coordinates are eye coordinates), `rotationYawHead` set, motion zeroed, sneaking cleared. In multiplayer without outside mode, a jump of 10 blocks or more also sends `/tp x y z yaw pitch` as chat.
- Every client player tick (`PlayerTickEvent` START, client side, the local player): `ticks++`. The camera therefore advances with **game ticks**, and partial ticks come from the render timer, which is exactly what Minema's fixed timer controls, so recording with the sync engine is frame-exact.
- `stop`: restores fov, third-person view, roll and game mode (`ClientProxy.control.restore()`, may send `/gamemode <old>`), unregisters, detaches the outside camera.
- It does not hide the HUD or the player's hand; set `mc.gameSettings.hideGUI` yourself (MCP Bridge already does for Minema takes).
- In single player the server-side player follows the client position through normal movement packets, but large jumps between shots are not teleports; chunks around a distant shot may not be loaded/sent in time. Teleport the server player near the shot before starting (or keep shots within render distance). **(inferred from the code above; verify in game)**

`mchorse.aperture.camera.CameraControl` (`AP/camera/CameraControl.java`), instance `ClientProxy.control`: `public CameraProfile currentProfile;` `public float roll = 0;` `cache()`, `restore()`, `reset()`, `getProfile(AbstractDestination destination)` (looks in the camera editor's profile list), `setRoll(float)`, `setRoll(float prev, float value)`, `resetRoll()`, `setFOV(float)`, `resetFOV()`, `setRollAndFOV(float roll, float fov)`, `getRoll(float partialTicks)`.

Commands:

- Server: `/aperture play <camera_profile> [target]` (permission level 2, `AP/commands/CommandAperture.java`). `camera_profile` is parsed with `new ResourceLocation(...)`: plain `shot1` or `server:shot1` = server profile, `client:shot1` = the target's client profile. Without `target` the sender must be a player (`getCommandSenderAsPlayer`); with `target` (a selector/name resolved by `getPlayer`) any sender works. There is **no `stop` sub-command and no tick argument** on the server command.
- Client (`/camera`, permission 0, each checks `ClientProxy.canUseCameraEditor()`): `/camera start [tick]` (starts `ClientProxy.control.currentProfile` at `tick`), `/camera stop`, `/camera reload`, `/camera to_tp`, `/camera default`, `/camera fov [fov]`, `/camera roll [roll]`, `/camera rotate [yaw] [pitch]`, `/camera step [x] [y] [z]` (relative values with `~`), and `/load_chunks`. Client commands only work when typed by the client (`ClientCommandHandler`); a server `executeCommand` cannot run them.

**How server code makes a player play a server-stored profile:**

```java
CameraUtils.sendProfileToPlayer("shot1", player, true, true);   // parse file, send, client selects + starts at tick 0
// or: CameraAPI.playCameraProfile(player, new ResourceLocation("server", "shot1"));  (force = false)
mchorse.aperture.network.Dispatcher.sendTo(new PacketCameraState(false), player);     // stop
```

The packet path always starts at **tick 0**. Starting at an arbitrary tick is only possible on the client: `ClientProxy.runner.start(profile, tick)` (or `/camera start <tick>` typed by the player, or `runner.setTick(tick)` after starting). In single player MCP Bridge can do that directly on the client thread (recipe E.9).

**How client code does it directly:** `CameraProfile p = CameraUtils.readProfileFromJSON(json); p.initiate(); ClientProxy.runner.start(p, tick);` … `ClientProxy.runner.stop();`. To make it also the editor's selection: `ClientProxy.getCameraEditor().profiles.addProfile(p)` after `p.setDestination(new ClientDestination(name))` (this calls `editor.setProfile`; the editor stores its selection in `ClientProxy.control.currentProfile`, assigned at `GuiCameraEditor.java:1014`, and `getProfile()` returns that field).

### B.9 Camera state at an arbitrary tick without playback

```java
Position pos = new Position();                 // fov 70, roll 0 as defaults
profile.applyProfile(tick, partialTick, pos);  // modifiers included
// pos.point.x/y/z (eye position), pos.angle.yaw/pitch/roll/fov
```

Works on either side for fixtures and the non-entity modifiers. Entity-based modifiers need the client world (B.5). `drag` is stateful (it remembers the previous sample), so sample ticks in increasing order. Duration: `profile.getDuration()`; fixture at a tick: `profile.atTick(tick)`; fixture start: `profile.calculateOffset(fixture)`. `/record camera` uses exactly this loop (`BB/commands/record/SubCommandRecordCamera.java:91-140`).

### B.10 Minema integration and editor events

`mchorse.aperture.camera.minema.MinemaIntegration` (`AP/camera/minema/MinemaIntegration.java`): `isLoaded()`, `isAvailable()` (checks that `info.ata4.minecraft.minema.MinemaAPI.getVersion` exists), `toggleRecording(boolean start) throws Exception`, `isRecording()`, `openMovies()`, `getMessage(Exception)`, `setName(String filename)` (sets `VideoHandler.customName`), `setEngineSpeed(float speed)`.

The editor's record button (`AP/client/gui/GuiMinemaPanel.java:299-425`):

1. Range: mode `FULL` = `0 .. profile.getDuration()`, `FIXTURE` = the selected fixture, `CUSTOM` = left/right fields.
2. `MinemaIntegration.setName(getFilename())`, `MinemaIntegration.toggleRecording(true)` (errors are shown in a modal).
3. Optional tracking export (`CameraExporter`).
4. `ClientProxy.EVENT_BUS.post(new CameraEditorEvent.Rewind(editor, start))`, `editor.timeline.setValueFromScrub(start)`, `editor.updatePlayer(start, 0)`, `editor.togglePlayback()` (starts the runner and posts `Playback`), `editor.root.setVisible(false)`.
5. Every frame `minema(ticks, partialTicks)`: when `ticks >= end` (or playback/Minema stopped early) → `editor.togglePlayback()` and `stop()` → `MinemaIntegration.toggleRecording(false)`, GUI shown again.

It needs the camera editor screen to be open. It syncs nothing else by itself; Blockbuster scenes follow through the events below.

Events (`AP/events/CameraEditorEvent.java`), posted on `mchorse.aperture.ClientProxy.EVENT_BUS` (client thread): `Init(GuiCameraEditor editor)`, `Scrubbed(editor, boolean isRunning, int position)`, `Playback(editor, boolean play, int position)`, `Rewind(editor, int position)`, `Options(editor)` (with `List<GuiAbstractConfigOptions> options`). `mchorse.aperture.events.CameraProfileChangedEvent(CameraProfile profile)` is posted on `MinecraftForge.EVENT_BUS` by `CameraProfile.setDirty`.

`GuiCameraEditor` members seen in use (full outline in Appendix A.2): `public GuiPlaybackScrub timeline` (`timeline.value`, `timeline.setValueFromScrub(int)`), `public GuiProfilesManager profiles` (`addProfile(CameraProfile)`, `addProfile(AbstractDestination)`, `profiles.list.getList()`), `public GuiMinemaPanel minema`, `setProfile(CameraProfile)`, `getProfile()`, `getRunner()`, `updateCameraEditor(EntityPlayer)`, `updatePlayer(long tick, float ticks)`, `togglePlayback()`, `postRewind(int tick)`, `postPlayback(int tick)`, `postPlayback(int tick, boolean playing)`, `saveProfile()`, `getPosition()`, `postOperation(Runnable)`.


---

## C. Metamorph 1.4

### C.1 Managers and API

`mchorse.metamorph.Metamorph`: `MOD_ID = "metamorph"`; config `loadEntityMorphs` (`load_entity_morphs`, default true), `morphInTightSpaces` (default false).

`mchorse.metamorph.api.MorphManager` (`MM/api/MorphManager.java`), both sides:

```java
public static final MorphManager INSTANCE = new MorphManager();
public Map<String, IAbility> abilities;   public Map<String, IAction> actions;   public Map<String, IAttackAbility> attacks;
public List<IMorphFactory> factories;                 // vanilla_pack.MetamorphFactory, mchorse.blockbuster_pack.BlockbusterFactory, ...
public Map<String, MorphSettings> activeSettings;
public Set<String> activeBlacklist;
public Map<String, String> activeMap;                 // name remapper
public final MorphList list = new MorphList();        // creative morph list (sections -> categories -> morphs)
public static boolean isBlacklisted(String name)
public void register()
public boolean hasMorph(String name)                  // after remap; false when blacklisted
public AbstractMorph morphFromNBT(NBTTagCompound tag) // null when tag is null, name unknown or blacklisted; REWRITES tag "Name" with the remapped name
public void applySettings(AbstractMorph morph)
public String morphNameFromEntity(Entity entity)      // EntityList.getKey(entity).toString()
public String remap(String name)
```

`morphFromNBT` asks the factories from last to first registered: `factory.hasMorph(name)` then `factory.getMorphFromNBT(tag)`. Always check the result for `null`.

`mchorse.metamorph.api.MorphAPI` (`MM/api/MorphAPI.java`), players only:

```java
public static boolean demorph(EntityPlayer player)                              // morph(player, null, false)
public static boolean morph(EntityPlayer player, AbstractMorph morph, boolean force)
public static boolean acquire(EntityPlayer player, AbstractMorph morph)
public static boolean acquire(EntityPlayer player, AbstractMorph morph, boolean notify)
```

`morph` on the server sends `PacketMorph` to the player, `PacketMorphPlayer` to trackers and `PacketMorphState`; without `force` it can refuse when the morph does not fit the space. Posts `MorphEvent.Pre` (cancelable) / `Post`.

Getters: `mchorse.metamorph.api.EntityUtils.getMorph(EntityLivingBase entity)` returns the morph of an `IMorphProvider` (Blockbuster `EntityActor`) or of the player capability, else null (`MM/api/EntityUtils.java:173-190`). `mchorse.metamorph.capabilities.morphing.Morphing.get(EntityPlayer)` returns `IMorphing` (`getCurrentMorph()`, `setCurrentMorph(AbstractMorph, EntityPlayer, boolean force)`, `demorph(EntityPlayer)`, `isMorphed()`, `getAcquiredMorphs()`, `acquireMorph(AbstractMorph)`).

Helpers: `mchorse.metamorph.api.MorphUtils.copy(AbstractMorph)` (null-safe deep copy; **always copy a morph before giving it to a second entity**), `toNBT(AbstractMorph)`, `morphToBuf(ByteBuf, AbstractMorph)`, `morphFromBuf(ByteBuf)`, `pause(AbstractMorph, AbstractMorph previous, int offset)`, `resume(AbstractMorph)`. `mchorse.metamorph.api.Morph` is the holder used by actors and model blocks: `get()`, `set(AbstractMorph)` (merges/animates when possible, returns boolean), `setDirect(AbstractMorph)`, `isEmpty()`, `copy()`, `fromNBT(NBTTagCompound)`, `toNBT()`.

Commands (`MM/commands/`): `/morph <target> [morph_name] [nbt]` (level 2, also allowed from command blocks; the target must be a player; without a name it demorphs; the NBT is merged with `Name` = morph_name), `/metamorph reload <blacklist|morphs|remapper>` (level 3), `/acquire_morph` (level 3; syntax not transcribed).

### C.2 `AbstractMorph` base NBT (`MM/api/morphs/AbstractMorph.java:616-712`)

| Key | Type | Notes |
|---|---|---|
| `Name` | string | selects the factory/class; `public String name` |
| `Settings` | compound | `MorphSettings` (abilities, action, attack, health, speed…); written only when `ForcedSettings` |
| `ForcedSettings` | boolean | always written |
| `DisplayName` | string | optional label in GUIs; `public String displayName` |
| `Favorite` | boolean | optional |
| `Keybind` | int | optional |
| `Hitbox` | compound | optional custom hitbox |

`public final NBTTagCompound toNBT()`, `public void toNBT(NBTTagCompound tag)`, `public void fromNBT(NBTTagCompound tag)` (calls `reset()` first), `copy()`, `create()`, `equals`, `canMerge(AbstractMorph)`.

### C.3 Morph names and classes

| `Name` | Class | Own NBT keys |
|---|---|---|
| any living entity registry name, e.g. `minecraft:zombie`, `minecraft:villager`, `modid:mob` | `mchorse.metamorph.api.morphs.EntityMorph` (some mobs have subclasses in `mchorse.vanilla_pack.morphs`: `IronGolemMorph`, `ShulkerMorph`, `UndeadMorph`) | `EntityData` (compound: the entity's own NBT, e.g. `{Profession:2}`, `{IsBaby:1b}`, `{Color:14b}`; position/UUID style keys are stripped by `EntityUtils.stripEntityNBT`), `Scale` (float), `Texture` (resource location), `BodyParts` (list) |
| `player` | `mchorse.vanilla_pack.morphs.PlayerMorph extends EntityMorph` | `Username` (string, read only) or `PlayerProfile` (game profile compound; this is what is written). Returns null when no profile can be resolved |
| `block` | `BlockMorph extends ItemStackMorph` | `Block` (string registry name), `Meta` (byte), `Pos` (int array of 3, optional), `Lighting` (boolean, default true) |
| `item` | `ItemMorph extends ItemStackMorph` | `Stack` (item compound `{id, Count, Damage, tag}`), `Transform` (string), `Texture` (string RL), `Animation` (boolean), `ItemFromEquipment` (boolean), `EquipmentSlot` (string slot name, default `mainhand`), `Lighting` |
| `label` | `LabelMorph` | `Label` (string), `Max` (int wrap width), `AnchorX`, `AnchorY` (float, default 0.5), `Color` (int RGB, default 0xffffff), `Shadow` (boolean), `ShadowX`, `ShadowY` (float, 1), `ShadowColor` (int), `Lighting` (boolean), `Background` (int ARGB), `Offset` (float, 3), `Billboard` (boolean) |
| `blockbuster.*` and the Blockbuster specials | see A.8 | |

`MetamorphFactory.hasMorph(name)` (`VP/MetamorphFactory.java:146-170`): `player` (any case), `block`, `item`, `label`, or a registered entity whose class extends `EntityLivingBase`.

### C.4 Body parts

`mchorse.metamorph.bodypart.BodyPartManager` (`public List<BodyPart> parts`; `toNBT()` returns a list or null; `fromNBT(NBTTagList)`), owned by morphs implementing `IBodyPartProvider` (`getBodyPart()`): `EntityMorph.parts`, `CustomMorph.parts`. In NBT it is the list `BodyParts`; each entry (`MM/bodypart/BodyPart.java:458-520`):

| Key | Type | Default | Meaning |
|---|---|---|---|
| `Limb` | string | `""` | limb of the parent model the part is attached to (for Blockbuster models a key of `Model.limbs`, e.g. `head`, `right_arm`; for vanilla mobs the names offered by the body-part editor) |
| `Morph` | compound | none | the attached morph (any morph, recursively) |
| `Items` | list of 6 item compounds | all empty | equipment of the part's dummy entity (index = `EntityEquipmentSlot.values()` order **(inferred)**) |
| `T` | float list [x, y, z] | 0, 0, 0 | translate |
| `S` | float list | 1, 1, 1 | scale |
| `R` | float list (degrees) | 180, 0, 0 | rotate |
| `Target` | boolean | false | `useTarget`: render with the owner entity instead of a dummy |
| `Enabled` | boolean | true | |
| `Animate` | boolean | true | |

Held items: an actor or fake player shows whatever is in its equipment slots (`equip` action, `EntityLivingBase.setItemStackToSlot`); a model block uses its `Items` list. To glue an item to a limb independently of equipment, add a body part: `{Limb:"right_arm",Morph:{Name:"item",Stack:{id:"minecraft:diamond_sword",Count:1b,Damage:0s}},T:[0f,-0.6f,0f]}`.

### C.5 Enumerating morphs

Structure: `MorphManager.INSTANCE.list` (`MM/api/creative/MorphList.java`) → `public List<MorphSection> sections` → `MorphSection.title`, `public List<MorphCategory> categories` → `MorphCategory.title`, `getMorphs()` (`List<AbstractMorph>`). `getTitle()` on both is `@SideOnly(Side.CLIENT)` (localized); use the `title` fields on the server. Sections registered: `UserSection("user")`, `vanilla_pack.MetamorphSection("entity")` (categories `generic`, `animal`, `hostile`, `boss`, or the mod id for modded mobs), `mchorse.blockbuster_pack.BlockbusterSection("blockbuster")` (`extra`, `structures`, and one `BlockbusterCategory` per model folder in `models`).

- **Client**: `MorphManager.INSTANCE.list.update(mc.world)` fills everything (**(inferred)**: this is what the creative morph GUI calls), then iterate.
- **Server**: do **not** call `list.update(world)`: `BlockbusterSection.update` sends a client-to-server packet (`Dispatcher.sendToServer(new PacketStructureListRequest())`, `BBP/BlockbusterSection.java:258-266`). Enumerate directly instead: entity morphs = `for (ResourceLocation rl : EntityList.getEntityNameList()) if (MorphManager.INSTANCE.hasMorph(rl.toString())) …` (the same loop `MetamorphSection.update` runs); Blockbuster models = `Blockbuster.proxy.models.models.keySet()` → `"blockbuster." + key`; the fixed specials from A.8 and C.3.

---

## D. Minema 3.7.1 (client only)

Mod id `minema`, `@Mod(clientSideOnly = true)`. Package `info.ata4.minecraft.minema`.

`MinemaAPI` (`MN/MinemaAPI.java`, `@SideOnly(Side.CLIENT)`), all `public static`:

```java
String getVersion()                               // Minema.VERSION
boolean isRecording()                             // CaptureSession.singleton.isEnabled()
File getCapturePath()                             // new File(config capturePath), default "movies" relative to the game dir
void setEngineSpeed(float speed)                  // only while a FixedTimer is installed (sync engine recording)
boolean toggleRecording(boolean start) throws Exception   // false when already in that state; start() may throw MinemaException
String getMessage(Exception e)                    // unwraps MinemaException
void doTrack(String name)                         // tracker export hook
```

`CaptureSession` (`MN/CaptureSession.java`): `public static final CaptureSession singleton`; `boolean isEnabled()`, `boolean startCapture()` (swallows errors, prints them to chat), `boolean start() throws Exception`, `boolean stopCapture()`, `Path getCaptureDir()`, `CaptureTime getTime()` (null before the first recording), `String getFilename()`, `void setFilename(String)`. `client.util.CaptureTime`: `getNumFrames()` int, `getVideoTime()` / `getRealTime()` long nanos, `getVideoTimeString()`, `getRealTimeString()`, `getAverageFPS()` double.

`Minema` (`MN/Minema.java`): `public static Minema instance`, `MinemaConfig getConfig()`, `boolean isInGame()`. Client command `/minema enable|disable` (permission 0, `ClientCommandHandler`).

`client.config.MinemaConfig`: `public final` fields of type `ConfigBoolean/ConfigInteger/ConfigDouble/ConfigString/ConfigEnum<T>` (`get()`, `set(T)`, `getDefault()`, `reset()`); `Configuration getConfigForge()` (call `.save()` to persist), `getFrameWidth()`, `getFrameHeight()`, `useFrameSize()`, `getFrameRate()`, `getFrameLimit()`. Fields and defaults:

| Field | Type, default | Field | Type, default |
|---|---|---|---|
| `useVideoEncoder` | boolean, true | `videoEncoderPath` | string, `ffmpeg` |
| `videoEncoderParams` | string, `-f rawvideo -pix_fmt bgr24 -s %WIDTH%x%HEIGHT% -r %FPS% -i - -vf %DEFVF% -c:v libx264 -preset ultrafast -tune zerolatency -qp 18 -pix_fmt yuv420p %NAME%.mp4` | `videoEncoderParamsAlpha` | string |
| `snapResolution` | enum `SnapResolution`, `MOD2` | `enableEncoderLogging` | boolean, true |
| `frameWidth`, `frameHeight` | int, 0 (= window size) | `frameRate` | double, 60 (1..240) |
| `frameLimit` | int, -1 (= unlimited) | `capturePath` | string, `movies` |
| `showOverlay` | boolean, false | `captureDepth` | boolean, false |
| `captureDepthDistance` | double, 0 | `depthBufferMotionBlur` | boolean, false |
| `recordGui` | boolean, true | `aaFastRenderFix` | boolean, false |
| `useAlpha`, `useAlphaScreenshot` | boolean, false | `heldFrames` | int, 1 (1..100) |
| `exportAECamera` | boolean, false | `motionBlurLevel` | enum `MotionBlur`, `DISABLE` |
| `motionBlurLinearMixing` | boolean, true | `engineSpeed` | double, 1.0 (0.01..1200) |
| `syncEngine` | boolean, true | `threadSync` | boolean, false |
| `entitySync` | boolean, true | `preloadChunks` | boolean, true |
| `forcePreloadChunks` | boolean, false | `disableCulling` | boolean, false |
| `shaderpack` | string, `""` | `renderDistance` | int, 0 (0..64) |
| `limitFramerate` | boolean, false | `vr`, `vrMetadata`, `vrSSRSupport` | boolean |

File name: `client.modules.video.AbstractVideoHandler.customName` (`public static String`) is consumed on the next start (then reset to null); empty = timestamp `yyyy-MM-dd_HH.mm.ss`. `getFrameLimit()` = `frameLimit * 2^(motion blur exponent)` when the encoder is used, so with motion blur the limit still counts **output** frames.

Sync engine and game ticks (`MN/client/modules/modifiers/TimerModifier.java`, `client/engine/FixedTimer.java`, `client/modules/SyncModule.java`):

- Active only when `syncEngine` (or `vr`) is on **and** the game is single player.
- `TimerModifier` replaces Minecraft's `Timer` with `FixedTimer(tps, fps, engineSpeed)`: every captured frame advances the game by exactly `engineSpeed * 20 / frameRate` ticks (plus partial tick), regardless of how long rendering takes. At 60 fps and speed 1 that is one game tick every 3 frames; `heldFrames` renders each step several times.
- `SyncModule` runs the integrated server tick in lockstep with each client tick (`doServerTickSync` / `wakeServerTick`), so server-side scene playback and client-side camera ticks cannot drift, and no frames are dropped. Real time is slower or faster than video time; poll `isRecording()` / `getTime().getNumFrames()` instead of sleeping for a fixed time.
- Capture starts with the frame after `start()`: `CaptureSession.onRenderTick` sets `isRecording` at the end of the first render tick. Recording stops by itself when `frameLimit > 0` and `getTime().getNumFrames() >= getFrameLimit()`.
- `start()` enables the modules in order: `ChunkPreloader`, `GameSettingsModifier`, `SyncModule`, `TimerModifier`, `DisplaySizeModifier` (resizes the framebuffer to `frameWidth`×`frameHeight`), `VideoHandler`, `VRVideoHandler`, `CaptureOverlay`, `CaptureNotification`, `AfterEffectsTracker`.

The reflection in `MinemaTools.java` matches all of this (0.4).

---

## E. Recipes

Server-thread code unless a snippet says client. Imports are omitted; class names are the ones given above. `world` is a `WorldServer`, `player` an `EntityPlayerMP`.

### E.1 Create and save a recording from frames

```java
Record record = new Record(name);
Frame prev = null;
for (double[] p : points)                       // one element per tick: x, y, z, yaw, pitch
{
    Frame f = new Frame();
    f.x = p[0]; f.y = p[1]; f.z = p[2];
    f.yaw = f.yawHead = f.bodyYaw = (float) p[3];
    f.hasBodyYaw = true;
    f.pitch = (float) p[4];
    f.onGround = true;
    if (prev != null) { f.motionX = f.x - prev.x; f.motionY = f.y - prev.y; f.motionZ = f.z - prev.z; }
    record.frames.add(f);
    record.actions.add(null);                   // keep actions.size() == frames.size()
    prev = f;
}
record.preDelay = 0;
record.postDelay = 0;
CommonProxy.manager.records.put(name, record);  // the live copy the next playback uses
RecordUtils.saveRecord(record);                 // throws IOException: writes <world>/blockbuster/records/<name>.dat,
                                                // rotates .dat~1..5, dirty = false, PacketUnloadFrames to clients
```

### E.2 Add any action by registry name + NBT

```java
Record record = CommonProxy.manager.get(name);             // throws Exception (FileNotFoundException when missing)
record.fillMissingActions();
if (tick < 0 || tick >= record.actions.size()) throw new IllegalArgumentException("tick out of range");
if (!ActionRegistry.NAME_TO_CLASS.containsKey(type)) throw new IllegalArgumentException("unknown action " + type);
Action action = ActionRegistry.fromName(type);             // throws Exception
if (snbt != null) action.fromNBT(JsonToNBT.getTagFromJson(snbt));   // throws NBTException
record.addAction(tick, action);                            // tick = frame index (no preDelay)
RecordUtils.saveRecord(record, true, false);               // persist now; actions are server-only, no client unload needed
// read back: record.getActions(tick) -> for each: ActionRegistry.NAME_TO_CLASS.inverse().get(a.getClass()), a.toNBT(tag)
```

Example: a pose change at tick 40 blended over 10 ticks: type `morph`, NBT `{Morph:{Name:"blockbuster.fred",Pose:"sitting",Animation:{Animates:1b,Duration:10}}}`.

### E.3 List, create, save a scene and add a replay with a morph

```java
List<String> names = CommonProxy.scenes.sceneFiles();
Map<String, Scene> loaded = CommonProxy.scenes.getScenes();          // playing/spawned scenes only

Scene scene = CommonProxy.scenes.load(name);                         // fresh, unregistered instance; null when no file
if (scene == null) { scene = new Scene(); scene.setId(name); scene.title = name; }

Replay replay = new Replay(recordName);
replay.name = "Bob";
replay.invincible = true;
replay.enableBurning = false;
replay.morph = MorphManager.INSTANCE.morphFromNBT(JsonToNBT.getTagFromJson("{Name:\"blockbuster.fred\",Skin:\"b.a:fred/skins/bob.png\"}"));
if (replay.morph == null) throw new IllegalArgumentException("unknown morph");
scene.replays.add(replay);

scene.setAudio("take1");            // optional: client file config/blockbuster/audio/take1.wav
scene.setAudioShift(0);
scene.startCommand = "";
scene.loops = false;

Scene live = CommonProxy.scenes.getScenes().get(name);
if (live != null && live.playing) live.stopPlayback(true);           // do not edit under a running take
CommonProxy.scenes.save(name, scene, false);                         // throws IOException; false = do not respawn actors
// rename / delete: CommonProxy.scenes.rename(from, to); CommonProxy.scenes.remove(name);  (files only; stop the scene first)
```

### E.4 Start, pause, seek and stop a scene

```java
Scene scene = CommonProxy.scenes.get(name, world);   // loaded instance or load + register; null when no file
if (scene == null) throw new IllegalArgumentException("no scene " + name);

// a) plain take from the beginning (what /scene play does)
if (!scene.playing) scene.startPlayback(0);

// b) frame-exact control (what the camera editor does)
scene.spawn(tick);            // actors appear frozen at tick; scene.playing == true
scene.resume(tick);           // run from tick   (resume(-1) = from the current tick)
scene.pause();                // freeze
scene.goTo(tick, true);       // scrub while paused or running; true = also replay actions on the way
scene.reload(tick);           // stopPlayback(true) + spawn(tick)

// status
boolean playing = scene.playing;            // spawned or running
boolean running = scene.isPlaying();        // at least one actor actually advancing
int sceneTick = scene.getTick();            // advances while running
int actorTick = scene.getCurrentTick();     // RecordPlayer.tick of the first unfinished actor
int length = scene.getMaxLength();          // longest replay incl. pre/post delay
for (Map.Entry<Replay, RecordPlayer> e : scene.actors.entrySet()) { EntityLivingBase actor = e.getValue().actor; }

scene.stopPlayback(true);     // removes actors, restores damage control, runs stopCommand
```

A scene obtained with `get` but neither started nor spawned is dropped from the manager at the end of the same server tick; call `get` again later instead of caching the object. A scene started with `startPlayback` stops by itself when all actors finish; a spawned scene (`sync` actors) pauses at the end instead and must be stopped explicitly.

### E.5 Spawn an actor with a morph and a name

```java
AbstractMorph morph = MorphManager.INSTANCE.morphFromNBT(JsonToNBT.getTagFromJson(snbt));
EntityActor actor = new EntityActor(world);
actor.setLocationAndAngles(x, y, z, yaw, pitch);
actor.rotationYawHead = actor.renderYawOffset = yaw;
actor.modify(morph, false, false);                 // morph + invisible flag
actor.setCustomNameTag("Bob");
actor.setAlwaysRenderNameTag(false);
actor.setEntityInvulnerable(true);
actor.enableBurning = false;
world.spawnEntity(actor);                          // spawn data carries the morph to clients

// later: change the morph of this idle actor and sync it
actor.modify(MorphUtils.copy(otherMorph), actor.invisible, false);
Dispatcher.sendToTracked(actor, new PacketModifyActor(actor));       // mchorse.blockbuster.network.Dispatcher

// play a recording on a one-off actor (dies at the end): register playback BEFORE spawning
EntityActor extra = new EntityActor(world);
extra.modify(morph, false, false);
if (CommonProxy.manager.play(recordName, extra, Mode.BOTH, true) != null) world.spawnEntity(extra);
```

### E.6 Place a model block with a morph and transforms

```java
BlockPos pos = new BlockPos(x, y, z);
int light = 0;                                     // 0..15
world.setBlockState(pos, Blockbuster.modelBlock.getDefaultState().withProperty(BlockModel.LIGHT, light), 3);
TileEntity te = world.getTileEntity(pos);
if (!(te instanceof TileEntityModel)) throw new IllegalStateException("no model tile at " + pos);
TileEntityModel model = (TileEntityModel) te;

model.setMorph(MorphManager.INSTANCE.morphFromNBT(JsonToNBT.getTagFromJson("{Name:\"blockbuster.alex\",Pose:\"sitting\"}")));
TileEntityModelSettings s = model.getSettings();
s.setX(0F); s.setY(1F); s.setZ(0F);                // blocks, relative to the block's bottom centre
s.setRx(0F); s.setRy(90F); s.setRz(0F);            // set ry explicitly: the constructor yaw comes from the last player placement
s.setUniform(true); s.setSx(1.5F); s.setSy(1.5F); s.setSz(1.5F);
s.setRotateYawHead(20F); s.setRotatePitch(-10F); s.setRotateBody(0F);
s.setShadow(true); s.setGlobal(true); s.setLightValue(light);
s.setSlot(new ItemStack(Items.DIAMOND_SWORD), 0);  // 0 mainhand, 1 offhand, 2 feet, 3 legs, 4 chest, 5 head
model.markDirty();

Dispatcher.sendToAllAround(new PacketModifyModelBlock(pos, model, true),
    new NetworkRegistry.TargetPoint(world.provider.getDimension(), pos.getX(), pos.getY(), pos.getZ(), 64));
// alternative full resync: IBlockState st = world.getBlockState(pos); world.notifyBlockUpdate(pos, st, st, 3);

// read back as NBT: NBTTagCompound tag = model.writeToNBT(new NBTTagCompound());
// bulk edit from NBT: model.readFromNBT(mergedTag); model.markDirty(); then sync as above
```

### E.7 Build a camera profile in code, serialize, save server-side and client-side

```java
CameraProfile profile = new CameraProfile(null);

IdleFixture idle = new IdleFixture(40);
idle.name.set("establishing");
idle.position.set(new Position(new Point(100.5, 70, -20.5), new Angle(0F, 10F, 0F, 70F)));   // yaw, pitch, roll, fov
profile.fixtures.add(idle);

PathFixture path = new PathFixture(100);
path.points.add(new Position(new Point(100.5, 70, -14.5), new Angle(0F, 10F, 0F, 70F)));
path.points.add(new Position(new Point(106, 72, -8), new Angle(45F, 15F, 0F, 60F)));
path.points.add(new Position(new Point(110, 71, 0), new Angle(90F, 5F, 0F, 50F)));
path.interpolation.set(InterpolationType.HERMITE);
path.interpolationAngle.set(InterpolationType.HERMITE);
LookModifier look = new LookModifier();
look.selector.set("@e[type=blockbuster:actor,name=Bob]");
look.offset.set(new Point(0, 1.6, 0));
path.modifiers.add(look);                          // fixture-local modifier
profile.fixtures.add(path);

KeyframeFixture key = new KeyframeFixture(80);
key.x.get().insert(0, 104.5);
key.z.get().insert(0, -6);
KeyframeChannel y = key.y.get();
y.get(y.insert(0, 66)).setInterpolation(KeyframeInterpolation.QUAD, KeyframeEasing.INOUT);
y.insert(80, 76);
key.yaw.get().insert(0, 0);
key.pitch.get().insert(0, 0);   key.pitch.get().insert(80, 45);
key.fov.get().insert(0, 70);    key.fov.get().insert(80, 40);
profile.fixtures.add(key);

CircularFixture orbit = new CircularFixture(80);
orbit.start.set(new Point(104.5, 66, 0.5));        // centre
orbit.distance.set(5F); orbit.circles.set(180F); orbit.offset.set(0F); orbit.pitch.set(15F);
profile.fixtures.add(orbit);

DollyFixture dolly = new DollyFixture(60);
dolly.position.set(new Position(new Point(100.5, 70, -20.5), new Angle(0F, 10F, 0F, 70F)));
dolly.distance.set(6F); dolly.yaw.set(0F); dolly.pitch.set(10F); dolly.interp.set(Interpolation.QUAD_INOUT);
profile.fixtures.add(dolly);

ShakeModifier shake = new ShakeModifier();         // global modifier
shake.active.set(24); shake.shake.set(6F); shake.shakeAmount.set(0.4F);
profile.modifiers.add(shake);

profile.initiate();
String json = CameraUtils.toJSON(profile);

// server side: <world>/aperture/cameras/shot1.json
CameraUtils.writeCameraProfile("shot1", json);     // throws IOException

// client side (client thread): <game dir>/config/aperture/cameras/<world name>/shot1.json
FileUtils.write(new File(mchorse.aperture.ClientProxy.getClientCameras(), "shot1.json"), json, StandardCharsets.UTF_8);

// JSON -> profile (validation by round trip): CameraProfile parsed = CameraUtils.readProfileFromJSON(json);
```

`LookModifier` and the other entity modifiers reference `net.minecraft.client.Minecraft`; construct them only in a JVM that has the client classes (single player is fine). On a dedicated server build the JSON text instead. `profile.fixtures.add` is used instead of `profile.add` to avoid posting `CameraProfileChangedEvent` on every call.

### E.8 Start / stop camera playback for a player from the server

```java
// start a server-stored profile at tick 0 on that player's client
CameraUtils.sendProfileToPlayer("shot1", player, true, true);        // force = true: always resend the file content
// or by resource location (server:<name> / client:<name>), without forcing:
CameraAPI.playCameraProfile(player, new ResourceLocation("server", "shot1"));
// play whatever profile the client currently has selected in its editor:
CameraAPI.playCurrentProfile(player);
// stop
mchorse.aperture.network.Dispatcher.sendTo(new PacketCameraState(false), player);
// as commands: "aperture play shot1 <playerName>" works from a non-player sender because a target is given
```

### E.9 Start / stop camera playback directly on the client (with a start tick)

```java
// any thread:
Minecraft mc = Minecraft.getMinecraft();
mc.addScheduledTask(() ->
{
    try
    {
        CameraProfile profile = CameraUtils.readProfileFromJSON(json);   // or CameraUtils.readProfile("shot1") in single player
        profile.initiate();
        mchorse.aperture.ClientProxy.control.currentProfile = profile;   // optional: makes /camera start use it too
        mchorse.aperture.ClientProxy.runner.start(profile, startTick);
    }
    catch (Exception e) { /* report */ }
});

// status / seek / stop (client thread)
CameraRunner runner = mchorse.aperture.ClientProxy.runner;
boolean running = runner.isRunning();
long tick = runner.ticks;
Position now = runner.getPosition();
runner.setTick(120);
runner.stop();
```

A complete synchronized take in single player (scene + camera + Minema), mirroring what the editor's record button does:

```java
// 1. server thread: freeze the scene on the first frame
Scene scene = CommonProxy.scenes.get(sceneName, world);
scene.spawn(startTick);
// 2. client thread: start Minema, then the camera
AbstractVideoHandler.customName = fileName;                 // via reflection in MCP Bridge
MinemaAPI.toggleRecording(true);
mchorse.aperture.ClientProxy.runner.start(profile, startTick);
// 3. server thread (schedule right after step 2): let the actors run
scene.resume(startTick);
// 4. client tick handler: when !runner.isRunning() or runner.ticks >= endTick
MinemaAPI.toggleRecording(false);  runner.stop();           // then on the server thread: scene.stopPlayback(true);
```

With Minema's sync engine the server tick and the client tick advance together, so the offset between step 2 and 3 is at most one tick and is constant between takes.

### E.10 Camera position at a tick, without playback

```java
CameraProfile profile = CameraUtils.readProfile("shot1");           // server file; throws Exception
profile.initiate();
long duration = profile.getDuration();
Position pos = new Position();
for (long t = 0; t <= duration; t++)
{
    profile.applyProfile(Math.min(t, duration - 1), t == duration ? 0.999F : 0F, pos);
    double x = pos.point.x, y = pos.point.y, z = pos.point.z;       // eye position
    float yaw = pos.angle.yaw, pitch = pos.angle.pitch, roll = pos.angle.roll, fov = pos.angle.fov;
}
```

(The end-of-profile handling `applyProfile(duration - 1, 0.999F, pos)` is the one `/record camera` uses.)

---


---
The machine-extracted appendices (class outlines and serialization code of the mods) are not included in this copy.
