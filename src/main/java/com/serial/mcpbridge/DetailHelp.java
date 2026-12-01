package com.serial.mcpbridge;

import com.serial.mcpbridge.detail.Expr;
import com.serial.mcpbridge.detail.Preview;

/** Reference text returned by the detail_help tool. */
final class DetailHelp {
    private DetailHelp() {}

    private static final String BASICS = "== detail_build: parametric models from small blocks ==\n"
            + "One call builds a whole model: shapes are combined, cut, repeated and textured in memory, merged into as few tiles as possible and then placed.\n"
            + "Targets: littletiles (grid 1..32 per block, any block texture plus color tint), chisel (Chisels and Bits, 16 bits per block, full solid blocks, no tint), blocks (normal blocks, 1 unit = 1 block).\n"
            + "\n"
            + "COORDINATES\n"
            + "origin [x,y,z] is a world block. Model coordinates are grid units measured from the min corner of that block: +x east, +y up, +z south. grid = units per block (default 16).\n"
            + "Units are continuous: cell i spans [i,i+1) and is filled when its centre is inside a shape. A box at 0 with size 16 fills cells 0..15; a sphere with center [8,8,8] and r 8 fits one block exactly at grid 16. "
            + "Fractions are fine. Negative coordinates reach into the blocks west / below / north of origin.\n"
            + "Any number may be an expression string: \"w/2-1\", \"8+3*sin(i*0.7)\". Operators: + - * / % ^ < <= > >= == != && || ! and c ? a : b. Functions: " + Expr.FUNCTIONS + ". "
            + "Variables come from vars, for loops, part params/args and grid. Do not name your own variables x, y or z.\n"
            + "\n"
            + "ARGUMENTS\n"
            + "origin, target, grid, dimension\n"
            + "materials {name: material}    named materials, used by name in mat\n"
            + "mat                           default material for ops without one\n"
            + "vars {name: number|expr}      variables for expressions\n"
            + "parts {name: [ops] | {params:{name:default}, materials:{..}, ops:[..]}}   reusable sub models (saved ones: detail_part)\n"
            + "ops [..]                      drawn in order, later ops overwrite earlier ones\n"
            + "clip [x1,y1,z1,x2,y2,z2]      nothing is drawn outside this box of model coordinates. A model replaces every block it touches, so a shape that dips "
            + "into the floor or leans into a wall leaves a hole there: clip the model to its room. (clip on a single shape uses that shape's own coordinates.)\n"
            + "edit (false)                  true = load what is already in the touched blocks (tiles, bits, full blocks) and rebuild the changed blocks, so cut / paint / keep work on existing builds "
            + "(cut a window into a wall that is already there). false = stamp the model onto the world.\n"
            + "mode                          littletiles placement mode when edit is false: overwrite (default), normal (free space only), fill, all, overwrite_all, replace\n"
            + "full_blocks (true)            whole blocks of one untinted full cube material become normal blocks instead of tiles\n"
            + "dry_run (false)               compute only, change nothing. Combine with preview to check a design first.\n"
            + "preview                       true, a view name or a list: returns rendered images of the model, no game window needed. Views: " + Preview.VIEWS + ". preview_size = pixels (default 640).\n";

    private static final String MATERIALS = "\nMATERIALS\n"
            + "\"minecraft:stone\"   \"minecraft:concrete:14\" (legacy meta)   \"minecraft:planks[variant=spruce]\"   \"minecraft:wool #AA3322\" or {block, color} (tint #RRGGBB or #AARRGGBB, littletiles only)   \"none\" (leave empty)\n"
            + "{mix:[m1, m2, [m3, weight]], scale: n|[x,y,z], seed, smooth: n}   random choice per cell of size scale; smooth = soft patches of about n cells instead of speckle\n"
            + "{vary: m, amount: 0.15, levels: 4, scale}   one block in several darker tints: natural variation for planks, stone, plaster\n"
            + "{brick: m, mortar: m, size:[length,height], gap: 1, bond: 0.5, plane: \"wall\"|\"floor\", along: \"x\"|\"z\"}   bricks, boards, tiles, shingles. Each brick samples m once, so a mix or vary gives per brick variation.\n"
            + "{checker:[a,b], size: n|[x,y,z]}     {stripes:[a,b,..], axis:\"y\", size: n|[n1,n2,..]}\n"
            + "{gradient:[a,b,..], axis:\"y\", from: u0, to: u1, dither: true}\n"
            + "{select: \"expression of x,y,z\", of:[m0,m1,..]}   the expression picks the index\n"
            + "Materials may use other named materials. Patterns are anchored to model coordinates so they line up across ops; add space:\"local\" to anchor one to the op instead. find_blocks looks up block ids.\n";

    private static final String OPS = "\nOPS - fields every op accepts\n"
            + "type      shape or container name\n"
            + "op        add (default) | cut (remove cells) | paint (recolor existing cells) | keep (fill empty cells only);  only: material = touch only cells of that plain material\n"
            + "mat       material name or inline material\n"
            + "move [dx,dy,dz]   rotate deg (about y, clockwise seen from above) or [rx,ry,rz]   scale n|[x,y,z]   mirror \"x\"|\"z\"|\"xz\"   pivot [x,y,z] (default: centre of the shape, [0,0,0] for group / part)\n"
            + "array     {count: n, step:[dx,dy,dz]} copies in a row, or {count:[nx,ny,nz], step:[dx,dy,dz]} a grid\n"
            + "radial    {count: n, center:[x,y,z], axis:\"y\", angle: 360, start: 0, rise: 0, face: true} copies around an axis; rise makes a spiral; face false keeps the orientation\n"
            + "symmetry  {x: c} or {z: c} or both: also draw the mirror image across the plane x = c (z = c)\n"
            + "clip      [x1,y1,z1,x2,y2,z2] keep only the part of the shape inside this box (shape coordinates)\n"
            + "Order: move / rotate / scale / mirror first, then array, then radial, then symmetry.\n"
            + "\nSHAPES\n"
            + "box       at [x,y,z] (min corner) or center, size [w,h,d]; hollow t (wall thickness); open \"top\"|\"x\"|\"y\"|\"z\" (leave those faces of a hollow box open); round r (rounded edges); round_axis \"y\" (round only around that axis)\n"
            + "sphere    center, r or radii [rx,ry,rz]; hollow t.   dome = upper half of a sphere\n"
            + "cylinder  base [x,y,z] (centre of the base), axis \"y\"|\"x\"|\"z\", r or radii [a,b], h; r2 = radius at the far end (taper); hollow t (tube); sides n (6 = hexagon, 8 = octagon), phase deg; arc [deg0,deg1] (slice, curved wall).   cone = cylinder ending in a point\n"
            + "torus     center, axis, R (ring radius), r (tube radius); arc; hollow\n"
            + "line      from, to, r (default 0.5 = one cell thick), r2 (taper)\n"
            + "path      points [[x,y,z],..], r, r2, smooth true (curve through the points), closed, sag n (rope hanging between the points)\n"
            + "prism     points [[u,v],..] polygon, axis \"z\" (polygon in x,y) | \"y\" (in x,z) | \"x\" (in z,y), from, depth; hollow t (outline only)\n"
            + "revolve   base, axis, profile [[radius,height],..] turned around the axis: columns, balusters, vases, spires, bells; smooth true; sides n (polygonal); arc; hollow t; closed true when the profile is a closed outline\n"
            + "wedge     at, size, dir \"+x\"|\"-x\"|\"+z\"|\"-z\" (the high side); flip true = hanging from the top\n"
            + "roof      at, size [w,h,d], style gable|hip|pyramid|shed, ridge \"x\"|\"z\" (gable), dir (shed, the high side), thickness t (shell; 0 = solid), curve p (1 straight, above 1 swept, below 1 bulged)\n"
            + "arch      at, size [width,height,thickness], axis \"z\"|\"x\" (the direction you walk through), style round|pointed|segmental|flat, rise; frame t = only the surround of that thickness. Use op cut for openings.\n"
            + "stairs    at, size [w,h,d], dir (the high side), steps n, open true = floating treads\n"
            + "voxels    at, palette {char: material}, layers [[row strings of layer 0], ..] (layer = y, row = z, char = x)\n"
            + "sprite    at, rows [strings, top row first], palette, facing \"z\"|\"x\"|\"y\", depth, pixel (cells per pixel): flat pixel art\n"
            + "expr      at, size, inside \"expression of x,y,z\" (relative to at, non zero = filled): any formula, e.g. terrain \"y < 6 + 4*noise(x/12, z/12)\"\n"
            + "\nCONTAINERS\n"
            + "group     ops [..] sharing mat / op / transform / copies; vars {..}\n"
            + "part      {\"part\": name, args:{param: value}, mats:{name_in_part: material}, move.., array..}: an instance of a part from parts or from the saved library\n"
            + "for       var \"i\", count n (or from / to / step), ops [..]: repeat with a variable for parametric rows, spirals, tapering\n";

    private static final String WORKFLOW = "\nWORKFLOW\n"
            + "1. detail_build with dry_run true and preview [\"iso\",\"front\"] to check the shape without touching the world. front shows the south side (largest z), back the north side, left the west side, right the east side; "
            + "iso looks from the south-east, iso2 north-east, iso3 north-west, iso4 south-west.\n"
            + "2. Build for real, then use screenshot (orbit) to see it with real textures and light. undo reverts a whole call.\n"
            + "3. Refine with more calls. edit true cuts into or repaints what is already there. Large builds: one call per section, keep repeated elements as parts (detail_part saves them for later calls).\n"
            + "detail_read shows what is already built (materials, boxes, layers, preview image).\n"
            + "Performance: LittleTiles draws every tile. Long runs of one material merge into one tile, noisy mixes do not: use scale 2 or more for speckle, put patterns on visible surfaces, make big volumes hollow.\n";

    private static final String EXAMPLE = "\nEXAMPLE (a small tower, grid 16)\n"
            + "{\"origin\":[100,64,200],\"grid\":16,\"dry_run\":true,\"preview\":[\"iso\",\"front\"],\n"
            + " \"materials\":{\n"
            + "  \"wall\":{\"brick\":{\"vary\":\"minecraft:concrete:0 #D9CFB8\",\"amount\":0.2,\"levels\":5},\"mortar\":\"minecraft:concrete:8\",\"size\":[10,4],\"gap\":1},\n"
            + "  \"trim\":\"minecraft:quartz_block\",\n"
            + "  \"tiles\":{\"brick\":{\"vary\":\"minecraft:concrete:14\",\"amount\":0.3},\"mortar\":\"minecraft:concrete:15\",\"size\":[5,3],\"gap\":1},\n"
            + "  \"glass\":\"minecraft:stained_glass:3\"},\n"
            + " \"parts\":{\"window\":{\"params\":{\"ww\":12,\"wh\":30},\"ops\":[\n"
            + "  {\"type\":\"arch\",\"op\":\"cut\",\"at\":[0,0,-2],\"size\":[\"ww\",\"wh\",20],\"style\":\"pointed\"},\n"
            + "  {\"type\":\"arch\",\"at\":[0,0,5],\"size\":[\"ww\",\"wh\",2],\"style\":\"pointed\",\"mat\":\"glass\"},\n"
            + "  {\"type\":\"arch\",\"at\":[-2,-2,-1],\"size\":[\"ww+4\",\"wh+4\",3],\"style\":\"pointed\",\"frame\":2,\"mat\":\"trim\"}]}},\n"
            + " \"ops\":[\n"
            + "  {\"type\":\"cylinder\",\"base\":[48,0,48],\"r\":40,\"h\":160,\"sides\":8,\"phase\":22.5,\"hollow\":8,\"mat\":\"wall\"},\n"
            + "  {\"type\":\"cylinder\",\"base\":[48,160,48],\"r\":44,\"h\":6,\"sides\":8,\"phase\":22.5,\"mat\":\"trim\"},\n"
            + "  {\"type\":\"revolve\",\"base\":[48,166,48],\"sides\":8,\"phase\":22.5,\"profile\":[[46,0],[30,30],[12,70],[1,120]],\"mat\":\"tiles\"},\n"
            + "  {\"part\":\"window\",\"move\":[42,60,10],\"radial\":{\"count\":4,\"center\":[48,0,48]}},\n"
            + "  {\"type\":\"arch\",\"op\":\"cut\",\"at\":[36,0,74],\"size\":[24,44,16],\"style\":\"round\"},\n"
            + "  {\"type\":\"sphere\",\"center\":[48,288,48],\"r\":3,\"mat\":\"minecraft:gold_block\"}]}\n"
            + "phase 22.5 turns the octagon so that flat sides face north, east, south and west. The window part faces north (its outside is the low z side); "
            + "radial turns copies of it to the other three sides. Remove dry_run to place it.\n";

    static String text(String topic) {
        switch (topic == null ? "all" : topic.toLowerCase()) {
            case "basics": return BASICS;
            case "materials": return MATERIALS;
            case "ops": case "shapes": return OPS;
            case "workflow": return WORKFLOW;
            case "example": case "examples": return EXAMPLE;
            default: return BASICS + MATERIALS + OPS + WORKFLOW + EXAMPLE;
        }
    }
}
