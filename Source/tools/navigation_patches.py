"""Reproducible, narrow changes to the pinned GPL navigation scheduler."""
def _base_path(text):
    before="\tlocal points = { { map = map, x = from.x, y = from.y, z = from.z } }\n\tfor i = 2, #drawn - 1 do"
    after="\tlocal points = { { map = map, x = from.x, y = from.y, z = from.z } }\n\t-- An off-mesh origin has no verified connector to the first reachable cell.\n\tif job.snapGoal and not startOK then points[1].breakAfter = true end\n\tfor i = 2, #drawn - 1 do"
    assert text.count(before)==1,'Pinned origin connector changed'
    text=text.replace(before,after,1)
    local_search="\t\t\t\t\tif search(st, sk, swim, a.node, S, b.own, nil, nil, roadSet, hz) then"
    connected="""\t\t\t\t\t-- RealMap: a scaffold can connect to this goal without an exit
\t\t\t\t\t-- to the region graph. Try the actual surfaces before using a
\t\t\t\t\t-- relocated origin. The same directed search refines the walk.
\t\t\t\t\tlocal localWalk = false
\t\t\t\t\tif a.node ~= a.own and from.z and to.z then
\t\t\t\t\t\tlocal _, _, _, startNode = own(st, from)
\t\t\t\t\t\tlocal _, _, _, goalNode = own(st, to)
\t\t\t\t\t\tif startNode == a.own and goalNode == b.own then
\t\t\t\t\t\t\tlocalWalk = search(st, sk, swim, a.own, S, b.own, nil, nil, roadSet, hz)
\t\t\t\t\t\t\tif localWalk then
\t\t\t\t\t\t\t\t-- connectPoint builds fresh entries. Leave cached trees untouched.
\t\t\t\t\t\t\t\ta.node, a.offset, a.realOffset = a.own, a.ownOffset, a.ownRealOffset
\t\t\t\t\t\t\t\tsource = {}
\t\t\t\t\t\t\tend
\t\t\t\t\t\tend
\t\t\t\t\tend
\t\t\t\t\tif localWalk or search(st, sk, swim, a.node, S, b.own, nil, nil, roadSet, hz) then"""
    assert text.count(local_search)==1,'Pinned local walking search changed'
    text=text.replace(local_search,connected,1)
    # Expose ordered terrain costs before drawing. Keep FindCost's default fast path.
    for old,new in (
        ("\tif not costOnly then\n\t\tGrid.Hold(job, st, sk)",
         "\tif not costOnly or (job and job.timed) then\n\t\tGrid.Hold(job, st, sk)"),
        ("\tif costOnly then\n\t\treturn cost\n\tend",
         "\tif costOnly and not (job and job.timed) then\n\t\treturn cost\n\tend"),
        ("\tlocal startOK, startTime = clearEnd(st, P, 1, from, true, P.w[1] > 0, limitOver(P, 1, 1), nil, true)",
         "\t-- RealMap: price terrain before smoothing, including on timed cost queries.\n\tlocal terrain = ns.MovementSpeed and ns.MovementSpeed:Terrain(P, n, tick)\n\tlocal startOK, startTime = clearEnd(st, P, 1, from, true, P.w[1] > 0, limitOver(P, 1, 1), nil, true)"),
        ("\tpoints.wet = wetYards",
         "\tpoints.wet = wetYards\n\tpoints.terrain = terrain\n\tif terrain and P.t[n] > 0 then\n\t\tfor i, j in ipairs(drawn) do\n\t\t\tpoints[i].travelAt = P.t[j] / P.t[n]\n\t\tend\n\tend"),
        ("\tlocal snappedGoal = false",
         "\tif job.timed then\n\t\tjob.connected = startOK and goalOK\n\t\tif costOnly then\n\t\t\tjob.terrain = terrain\n\t\t\treturn cost\n\t\tend\n\tend\n\tlocal snappedGoal = false"),
        ("\treturn run(job.map, job.from, job.to, job.waterWalking, job.costOnly, job.hazards, job)",
         "\tif job.timed then\n\t\treturn ns.MovementSpeed:Compare(job, run)\n\tend\n\treturn run(job.map, job.from, job.to, job.waterWalking, job.costOnly, job.hazards, job)"),
        # RealMap directed terrain checks and route comparison.
        ("\tlocal n = #P.x\n\tif st.D.ceiling and ns.PathCeilingAt then",
         "\t-- RealMap: keep connected entrances ahead of drops into a covered floor.\n\tif ns.Passages and (job.snapGoal or job.timed) then\n\t\tcost = ns.Passages.Refine(st, P, job, add, cost)\n\tend\n\tlocal n = #P.x\n\tif st.D.ceiling and ns.PathCeilingAt then"),
        ("\tif job.timed then\n\t\tjob.connected = startOK and goalOK",
         "\t-- RealMap checks the directed edges before accepting an approach.\n\tif ns.TerrainRoutes and (job.snapGoal or job.timed) then\n\t\tjob.trace = ns.TerrainRoutes.Trace(st, P)\n\t\tif not job.trace then return nil, \"unverified\" end\n\tend\n\tif job.timed then\n\t\tlocal _, _, _, goalNode = own(st, to)\n\t\tjob.connected = startOK and goalOK and goalNode ~= nil"),
        ("\tdrawn[#drawn + 1] = n\n\tlocal points = { { map = map, x = from.x, y = from.y, z = from.z } }",
         "\tdrawn[#drawn + 1] = n\n\tif job.trace then\n\t\tdrawn = ns.TerrainRoutes.Check(st, P, drawn, links, from, to, own, startOK, snappedGoal)\n\tend\n\tlocal points = { { map = map, x = from.x, y = from.y, z = from.z } }"),
        ("\t\treturn ns.MovementSpeed:Compare(job, run)",
         "\t\treturn ns.TerrainRoutes.Compare(job, run)"),
    ):
        assert text.count(old)==1,'Pinned terrain timing hook changed'
        text=text.replace(old,new,1)
    # Bound local entrance vectors and reuse directional middle segments.
    for old, new in (
        ("-- rule-ignore: file-size-no-growth",
         "-- Modified 2026-12-15: bound local entrance work and reuse exact interior walks.\n-- rule-ignore: file-size-no-growth"),
        ("local function search(st, k, swim, source, tree, goal, targets, left, roads, hz, reverse)",
         "local function search(st, k, swim, source, tree, goal, targets, left, roads, hz, reverse, limit)"),
        ("\ttree.gen = tree.gen + 1\n\tlocal gen = tree.gen\n\ttree.k = k",
         "\ttree.gen = tree.gen + 1\n\ttree.exhausted = nil\n\tlocal gen = tree.gen\n\ttree.k = k"),
        ("\twhile hn > 0 do\n\t\tu = pop()\n\t\tui = u + 1",
         "\twhile hn > 0 do\n\t\tif limit and hk[1] > limit then return false end\n\t\tu = pop()\n\t\tui = u + 1"),
        ("\treturn goal == nil\nend\n\nlocal function reached",
         "\ttree.exhausted = true\n\treturn goal == nil\nend\n\nlocal function reached"),
        ("local function endpoint(st, swim, tree, k, node, roadsOn, hz, reverse)",
         "local function endpoint(st, swim, tree, k, node, roadsOn, hz, reverse, limit)"),
        ("\tsearch(st, k, swim, node, tree, nil, targets, left, roadsOn and Grid.roads(st, k), hz, reverse)",
         "\tsearch(st, k, swim, node, tree, nil, targets, left, roadsOn and Grid.roads(st, k), hz, reverse, limit)"),
        ("local function connect(st, swim, k, node, roadsOn, hz, reverse)",
         "local function connect(st, swim, k, node, roadsOn, hz, reverse, limit)"),
        ("\tlocal entry = st.ends[key]\n\tif not entry then",
         "\tlocal entry = st.ends[key]\n\tif limit and (not entry or entry.node ~= node) then\n\t\t-- A finite local walk bounds both directed entrance searches.\n\t\t-- Their partial vectors must never enter the full endpoint cache.\n\t\tlocal tree = Tree()\n\t\tendpoint(st, swim, tree, k, node, roadsOn, hz, reverse, limit)\n\t\tlocal edges, reals = connections(st, tree, k)\n\t\treturn node, edges, reals, tree\n\tend\n\tif not entry then"),
        ("local function connectPoint(st, swim, k, node, point, roadsOn, hz, inbound)",
         "local function connectPoint(st, swim, k, node, point, roadsOn, hz, inbound, limit)"),
        (" = connect(st, swim, k, start, roadsOn, hz, inbound)",
         " = connect(st, swim, k, start, roadsOn, hz, inbound, limit)"),
        ("\tlocal starts, source, sourceReal, sourceVia = connectPoint(st, swim, sk, sc, from, roadsOn, hz)\n",
         "\t-- RealMap: try a small directed walk only on the exact measured\n\t-- surfaces. Both end connectors are shared by any regional route,\n\t-- and all remaining edge costs are nonnegative. Keep every entrance\n\t-- within the local cost, including exits to a cheaper adjacent tile.\n\tlocal limit\n\tif job and job.timed and sk == gk and from.z and to.z and (from.x-to.x)^2+(from.y-to.y)^2 <= 128^2 then\n\t\tlocal _, _, _, a = own(st, from)\n\t\tlocal _, _, _, b = own(st, to)\n\t\tif a == sc and b == gc and search(st, sk, swim, sc, S, gc, nil, nil,\n\t\t\troadsOn and Grid.roads(st, sk), hz, false, 160) then\n\t\t\tlimit = S.g[gc + 1]\n\t\tend\n\tend\n\tlocal starts, source, sourceReal, sourceVia = connectPoint(st, swim, sk, sc, from, roadsOn, hz, nil, limit)\n"),
        (" = connectPoint(st, swim, gk, gc, to, roadsOn, hz, true)",
         " = connectPoint(st, swim, gk, gc, to, roadsOn, hz, true, limit)"),
        ("\t\t\t\t\tif localWalk or search(st, sk, swim, a.node, S, b.own, nil, nil, roadSet, hz) then",
         "\t\t\t\t\t-- An exhausted search from the same node proved that a\n\t\t\t\t\t-- disconnected layer cannot be reached inside this tile.\n\t\t\t\t\tlocal unreachable = a.tree and a.tree.exhausted and not reached(a.tree, b.own)\n\t\t\t\t\tif limit or localWalk or (not unreachable and search(st, sk, swim, a.node, S, b.own, nil, nil, roadSet, hz)) then"),
        ("\t\t\tsearch(st, sk, swim, directFrom, S, directTo, nil, nil, roadsOn and Grid.roads(st, sk), hz)",
         "\t\t\tif not limit or directFrom ~= sc or directTo ~= gc then\n\t\t\t\tsearch(st, sk, swim, directFrom, S, directTo, nil, nil, roadsOn and Grid.roads(st, sk), hz)\n\t\t\tend"),
        ("\tlocal R = trees.R\n\tfor i = #hops, 2, -1 do",
         "\tlocal R = trees.R\n\t-- RealMap: reuse only immutable directed interior walks on this\n\t-- mesh. Endpoints, timing, passage checks and drawing stay live.\n\t-- Threat-aware and custom profiles always run their own searches.\n\tlocal memo\n\tif job and job.timed and (not hz or (ns.WalkProfile and hz == ns.WalkProfile(map, nil))) then\n\t\tmemo = st.rmfWalks or { index = 0, keys = {} }\n\t\tst.rmfWalks = memo\n\tend\n\tfor i = #hops, 2, -1 do"),
        ("\t\t\tif ka == kb and search(st, ka, swim, ea, R, eb, nil, nil, roadsOn and Grid.roads(st, ka), hz) then\n\t\t\t\tlocal nodes = trace(R, eb, {})\n\t\t\t\taddAll(ka, nodes, #nodes, 1, -1)",
         "\t\t\tlocal tag = memo and ka == kb and table.concat({a,b,swim,roadsOn and offroad or 1},\":\")\n\t\t\tlocal nodes = tag and memo[tag]\n\t\t\tif nodes then\n\t\t\t\tgrid(st, ka)\n\t\t\telseif ka == kb and search(st, ka, swim, ea, R, eb, nil, nil, roadsOn and Grid.roads(st, ka), hz) then\n\t\t\t\tnodes = trace(R, eb, {})\n\t\t\t\tif tag and #nodes <= 128 and not memo[tag] then\n\t\t\t\t\tlocal slot = memo.index % 128 + 1\n\t\t\t\t\tlocal old = memo.keys[slot]\n\t\t\t\t\tif old then memo[old] = nil end\n\t\t\t\t\tmemo.keys[slot], memo.index, memo[tag] = tag, slot, nodes\n\t\t\t\tend\n\t\t\tend\n\t\t\tif nodes then\n\t\t\t\taddAll(ka, nodes, #nodes, 1, -1)"),
    ):
        assert text.count(old)==1,'Pinned route latency hook changed'
        text=text.replace(old,new,1)
    for old,new in (
        ("-- Modified 2026-12-15: bound local entrance work and reuse exact interior walks.",
         "-- Modified 2026-12-15: bound local entrance work, reuse exact interior walks and verify departure bounds."),
        ("local offroad = hz and hz.roadFactor or OFFROAD\n\n\tlocal S, G",
         "local offroad = hz and hz.roadFactor or OFFROAD\n\t-- The built-in road-only profile always charges a hazard multiplier of one.\n\tlocal weighted = hz and (not ns.WalkProfile or hz ~= ns.WalkProfile(map, nil))\n\n\tlocal S, G"),
        ("local factor = hz and hazard(st, hz, u, v) or 1\n\t\t\t\t\t\tif custom and floor(v / 4096) == floor(u / 4096) then",
         "local factor = weighted and hazard(st, hz, u, v) or 1\n\t\t\t\t\t\tif custom and floor(v / 4096) == floor(u / 4096) then"),
        ("\tpoints.wet = wetYards",
         "\t-- A measured start on its own cell reached the regional graph without\n\t-- a snap or a ledge rescue. Save only the proof on this drawn trail.\n\tif job.timed and job.connected and from.z and sk ~= gk and starts[1].node == sc and next(source)\n\t\tand job.timed.fastest and job.timed.swim * st.swim <= job.timed.fastest then\n\t\tlocal _, lc = locate(st, from.x, from.y)\n\t\tpoints.startOnMesh = cellOf(st, sk, sc) == lc\n\tend\n\tpoints.wet = wetYards"),
        ("---@return number\nfunction Path.LowerBound(map, from, to)",
         "---@param trail? table Verified direct walk starting at from\n---@return number\nfunction Path.LowerBound(map, from, to, trail)"),
        ("return max(0, gap - (4 * SNAP + 1) * SQRT2 * cs) * max(0, 1 - 0.5 / cs)",
         "-- Only the same measured departure can drop its two SNAP allowances.\n\t-- Keep both at the far end and the rounding allowance at both ends.\n\tlocal p = trail and trail.startOnMesh and trail[1]\n\tlocal aligned = p and not p.breakAfter and p.map == map and p.z and to.z\n\t\tand p.x == from.x and p.y == from.y and p.z == from.z\n\tlocal spare = aligned and 2 * SNAP or 4 * SNAP\n\treturn max(0, gap - (spare + 1) * SQRT2 * cs) * max(0, 1 - 0.5 / cs)"),
        ("if job and job.timed and (not hz or (ns.WalkProfile and hz == ns.WalkProfile(map, nil))) then",
         "if job and job.timed and not weighted then"),
    ):
        assert text.count(old)==1,'Pinned routing optimization input changed'
        text=text.replace(old,new,1)
    return text

def _base_grid(text):
    for old,new in (
        ("-- rule-ignore: file-size-no-growth - the decoded walking grid",
         "-- Modified 2026-12-16: let observed outdoor walks reject links and dry swim detours.\n"
         "-- Modified 2026-12-15: index road ratios without expanding every entrance.\n-- rule-ignore: file-size-no-growth - the decoded walking grid"),
        ("for _, node in ipairs(nodesOf(st, k)) do\n\t\t\tdata.at[node] = offset\n\t\t\toffset = offset + #adjacent(st, node) / 3",
         "-- The full outbound degree already includes the road-only tail.\n\t\t-- Reading the lists here would decode every unvisited entrance.\n\t\tlocal nodes = nodesOf(st, k)\n\t\tlocal degree = st.outDeg[k]\n\t\tfor i, node in ipairs(nodes) do\n\t\t\tdata.at[node] = offset\n\t\t\toffset = offset + degree[i]"),
        # OutdoorShortcuts passes a private cost buffer for learned walks.
        # A swimming chord must stay in water even between recorded points.
        ("local costs = sightOnly and sightCosts or nil",
         "local costs = sightOnly and sightCosts or P.walkCosts"),
        ("(not costs or costs[j] == 0)\n",
         "(not costs or costs[j] == 0)\n"
         "\t\t\t\t\t\t\tand (not P.wetOnly or grid(st, nk)[nn + 1] == 2)\n"),
    ):
        assert text.count(old)==1,'Pinned PathGrid input changed: '+old.splitlines()[0]
        text=text.replace(old,new,1)
    return text

def _base_jobs(text):
    text=text.replace('\r\n','\n')
    changes=[
        ('\tif InCombatLockdown and InCombatLockdown() then',
         '\tlocal combat = ns.Read and ns.Read(InCombatLockdown) == true or (not ns.Read and InCombatLockdown and InCombatLockdown())\n\tif combat and not Path.combatBudget then'),
        ('\tlocal finish = began + Path.budget',
         '\tlocal budget = combat and Path.combatBudget or Path.budget\n\tlocal finish = began + budget'),
        ('t0 + (not job.front and #queue > 0 and Path.budget / 2 or Path.budget)',
         't0 + (not job.front and #queue > 0 and budget / 2 or budget)')]
    for before,after in changes:
        assert text.count(before)==1,'Pinned scheduler changed: '+before
        text=text.replace(before,after,1)
    return '-- Modified 2026-12-03: opt-in combat slices use Path.combatBudget; retain cancellation and shared deadlines.\n'+text


def _apply_routing_changes(text, edits):
    # Apply each hunk only once against its expected, namespaced input.
    for before, after in edits:
        if text.count(before) != 1:
            raise ValueError('Unexpected routing source near ' + repr(before[:80]))
        text = text.replace(before, after, 1)
    return text


def patch_path(text):
    return _apply_routing_changes(_base_path(text), (
        ("""
-- Modified 2026-12-15: bound local entrance work, reuse exact interior walks and verify departure bounds.
""",
         """
-- Modified 2026-12-23: reuse the selected local search and precompute interior step offsets.
-- Modified 2026-12-15: bound local entrance work, reuse exact interior walks and verify departure bounds.
"""),
        ("""local opposite = Grid.OPPOSITE
local outgoing, hasDirection = {}, {}
for mask = 0, 255 do
\tlocal steps, directions = {}, {}
\tfor d = 0, 7 do
\t\tif floor(mask / 2 ^ d) % 2 == 1 then
\t\t\tsteps[#steps + 1], directions[d] = d, true
\t\tend
\tend
\toutgoing[mask], hasDirection[mask] = steps, directions
end
local function directedBaseSteps(m, C, u, ux, uy, reverse, visit)
\tif reverse then
\t\tfor d = 0, 7 do
""",
         """local opposite = Grid.OPPOSITE
local outgoing, hasDirection = Grid.outgoing, Grid.hasDirection
-- The bake stores the same eight directions on every tile. Only boundary
-- cells need per-step range checks. Keep the original order for equal costs.
local lengths = {}
for d = 0, 7 do lengths[d] = d < 4 and 1 or SQRT2 end
local function directedBaseSteps(m, C, u, ux, uy, reverse, visit, offsets)
\tif offsets and ux > 0 and ux < C - 1 and uy > 0 and uy < C - 1 then
\t\tif reverse then
\t\t\tfor d = 0, 7 do
\t\t\t\tlocal v = u + offsets[d]
\t\t\t\tif hasDirection[m[v + 1]][opposite[d]] then visit(v, lengths[d]) end
\t\t\tend
\t\telse
\t\t\tlocal steps = outgoing[m[u + 1]]
\t\t\tfor i = 1, #steps do
\t\t\t\tlocal d = steps[i]
\t\t\t\tvisit(u + offsets[d], lengths[d])
\t\t\tend
\t\tend
\telseif reverse then
\t\tfor d = 0, 7 do
"""),
        ("""\tlocal N = C * C
\tlocal g, r, par, stamp, closed = tree.g, tree.r, tree.par, tree.stamp, tree.closed
""",
         """\tlocal N = C * C
\tlocal offsets = st.rmfOffsets
\tif fmt >= 4 and not offsets then
\t\toffsets = {}
\t\tfor d = 0, 7 do offsets[d] = DX[d] * C + DY[d] end
\t\tst.rmfOffsets = offsets
\tend
\tlocal g, r, par, stamp, closed = tree.g, tree.r, tree.par, tree.stamp, tree.closed
"""),
        ("""\t\t\tif u < N and fmt >= 4 then
\t\t\t\tdirectedBaseSteps(m, C, u, ux, uy, reverse, relax)
\t\t\telseif u < N then
""",
         """\t\t\tif u < N and fmt >= 4 then
\t\t\t\tdirectedBaseSteps(m, C, u, ux, uy, reverse, relax, offsets)
\t\t\telseif u < N then
"""),
        ("""\tlocal cached = st.paths[key]
\tlocal hops, cost, directFrom, directTo
\tlocal x0, y0, cs = st.x0, st.y0, st.cs
""",
         """\tlocal cached = st.paths[key]
\tlocal hops, cost, directFrom, directTo, directGen
\tlocal x0, y0, cs = st.x0, st.y0, st.cs
"""),
        ("""\t\t\t\t\t\t\tdirect, directReal, directFrom, directTo = gv, rv, a.node, b.own
\t\t\t\t\t\tend
""",
         """\t\t\t\t\t\t\tdirect, directReal, directFrom, directTo = gv, rv, a.node, b.own
\t\t\t\t\t\tdirectGen = S.gen
\t\t\t\t\t\tend
"""),
        ("""\t\tif a == START and b == GOAL then
\t\t\tif not limit or directFrom ~= sc or directTo ~= gc then
\t\t\t\tsearch(st, sk, swim, directFrom, S, directTo, nil, nil, roadsOn and Grid.roads(st, sk), hz)
""",
         """\t\tif a == START and b == GOAL then
\t\t\t-- Only this request can reuse the exact winning A* tree. A later
\t\t\t-- surface probe can overwrite S, and cached hops have no generation.
\t\t\tif S.gen ~= directGen and (not limit or directFrom ~= sc or directTo ~= gc) then
\t\t\t\tsearch(st, sk, swim, directFrom, S, directTo, nil, nil, roadsOn and Grid.roads(st, sk), hz)
"""),
    ))


def patch_grid(text):
    return _apply_routing_changes(_base_grid(text), (
        ("""
-- Modified 2026-12-16: let observed outdoor walks reject links and dry swim detours.
""",
         """
-- Modified 2026-12-23: resolve common directed landings once and share step masks with local searches.
-- Modified 2026-12-16: let observed outdoor walks reject links and dry swim detours.
"""),
        ("""local OPPOSITE = { [0] = 1, 0, 3, 2, 7, 6, 5, 4 }
local DIRECTION = {} -- [(dx + 1) * 3 + dy + 1] = direction
""",
         """local OPPOSITE = { [0] = 1, 0, 3, 2, 7, 6, 5, 4 }
-- Keep the bake's order, including for ties in the walking search.
local outgoing, hasDirection, singleLayer = {}, {}, {}
for mask = 0, 255 do
\tlocal steps, directions = {}, {}
\tfor d = 0, 7 do
\t\tif floor(mask / 2 ^ d) % 2 == 1 then
\t\t\tsteps[#steps + 1], directions[d] = d, true
\t\tend
\tend
\toutgoing[mask], hasDirection[mask] = steps, directions
end
for layer = 0, 5 do singleLayer[2 ^ layer] = layer end
local DIRECTION = {} -- [(dx + 1) * 3 + dy + 1] = direction
"""),
        ("""\t\t\tlocal bits = masks[from + 1]
\t\t\tif bits == 0 then
\t\t\t\treturn
\t\t\tend
\t\t\tlocal cell = from < N and from or at[from + 1]
\t\t\tlocal x, y = floor(cell / C), cell % C
\t\t\tfor d = 0, 7 do
\t\t\t\tif bits % 2 == 1 then
\t\t\t\t\tlocal dx, dy = DX[d], DY[d]
\t\t\t\t\tlocal layer, landing
\t\t\t\t\tif implicit then
\t\t\t\t\t\tlocal tx, ty = x + dx, y + dy
\t\t\t\t\t\tif tx >= 0 and ty >= 0 and tx < C and ty < C then
\t\t\t\t\t\t\tlocal target = tx * C + ty
\t\t\t\t\t\t\tlocal first = at[-(target + 1)]
\t\t\t\t\t\t\tif from < N then
\t\t\t\t\t\t\t\tif first and at[first + 2] ~= target then
\t\t\t\t\t\t\t\t\tlayer, landing = 1, first
\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\telseif not first then
\t\t\t\t\t\t\t\tlayer, landing = 0, val[target + 1] ~= 0 and target
\t\t\t\t\t\t\tend
\t\t\t\t\t\tend
\t\t\t\t\tend
\t\t\t\t\tif layer == nil then
""",
         """\t\t\tlocal bits = masks[from + 1]
\t\t\tif bits == 0 then return end
\t\t\tlocal cell = from < N and from or at[from + 1]
\t\t\tlocal source = from < N and 1 or from - at[-(cell + 1)] + 2
\t\t\tlocal x, y = floor(cell / C), cell % C
\t\t\tlocal steps = outgoing[bits % 256]
\t\t\tfor i = 1, #steps do
\t\t\t\tlocal d = steps[i]
\t\t\t\tlocal dx, dy = DX[d], DY[d]
\t\t\t\tlocal tx, ty = x + dx, y + dy
\t\t\t\tlocal target, first, layer, landing
\t\t\t\tif tx >= 0 and ty >= 0 and tx < C and ty < C then
\t\t\t\t\ttarget = tx * C + ty
\t\t\t\t\tfirst = at[-(target + 1)]
\t\t\t\t\tif implicit then
\t\t\t\t\t\tif from < N then
\t\t\t\t\t\t\tif first and at[first + 2] ~= target then
\t\t\t\t\t\t\t\tlayer, landing = 1, first
\t\t\t\t\t\t\tend
\t\t\t\t\t\telseif not first then
\t\t\t\t\t\t\tlayer, landing = 0, val[target + 1] ~= 0 and target
\t\t\t\t\t\tend
\t\t\t\t\tend
\t\t\t\tend
\t\t\t\tif layer ~= nil then
\t\t\t\t\tordinal = ordinal + 1
\t\t\t\t\tif ordinal == nextOverride then
\t\t\t\t\t\toverride = readLanding(from, dx, dy, override)
\t\t\t\t\t\tadvanceOverride()
\t\t\t\t\t\tlayer = nil
\t\t\t\t\tend
\t\t\t\telse
\t\t\t\t\t-- A single explicit layer needs no bit loop or second lookup
\t\t\t\t\t-- of its source cell. Keep escapes and multi-layer records intact.
\t\t\t\t\tlayer = target and singleLayer[B64[byte(s, pos)]]
\t\t\t\t\tif layer == nil then
"""),
        ("""\t\t\t\t\telse
\t\t\t\t\t\tordinal = ordinal + 1
\t\t\t\t\t\tif ordinal == nextOverride then
\t\t\t\t\t\t\toverride = readLanding(from, dx, dy, override)
\t\t\t\t\t\t\tadvanceOverride()
\t\t\t\t\t\telse
\t\t\t\t\t\t\tlink(from, dx, dy, layer, 0, false, nil, landing)
\t\t\t\t\t\tend
""",
         """\t\t\t\t\telse
\t\t\t\t\t\tpos = pos + 1
\t\t\t\t\t\tif layer == 0 then
\t\t\t\t\t\t\tlanding = val[target + 1] ~= 0 and target
\t\t\t\t\t\telseif first and at[first + layer] == target then
\t\t\t\t\t\t\tlanding = first + layer - 1
\t\t\t\t\t\tend
"""),
        ("""\t\t\t\t\tend
\t\t\t\tend
\t\t\t\tbits = floor(bits / 2)
\t\t\tend
""",
         """\t\t\t\t\tend
\t\t\t\tend
\t\t\t\tif layer ~= nil then
\t\t\t\t\t-- These zero-cost directed steps have neither WALK nor FREE.
\t\t\t\t\t-- Store the inverse in the inbound index only.
\t\t\t\t\tlocal delta = dx + 16 * dy
\t\t\t\t\tadd(links, from, 136 + delta + 256 * (layer + 1))
\t\t\t\t\tif landing then add(back, landing, 136 - delta + 256 * source) end
\t\t\t\tend
\t\t\tend
"""),
        ("""\t-- An ordinary base step moves one cell: a zero offset, or one of more than a cell, can only be a link.
\tif node < C * C and (dx ~= 0 or dy ~= 0) and abs(dx) <= 1 and abs(dy) <= 1 then
\t\tlocal open
""",
         """\t-- An ordinary base step moves one cell: a zero offset, or one of more than a cell, can only be a link.
\t-- Within one current-format grid a water-permitted step needs only
\t-- its directed bit. Read the grid once, then still check every layer link.
\tlocal localGrid = tk == k and water and st.fmt >= 4 and not st.steep and grid(st, k)
\tif localGrid then
\t\tif node < C * C and abs(dx) <= 1 and abs(dy) <= 1 then
\t\t\tlocal d = DIRECTION[(dx + 1) * 3 + dy + 1]
\t\t\tif d and hasDirection[st.moves[k][node + 1]][d] then
\t\t\t\tcount = 1
\t\t\t\toutK[1], outN[1] = k, tlc
\t\t\t\tif outC then outC[1] = 0 end
\t\t\t\tif outW then outW[1] = false end
\t\t\tend
\t\tend
\telseif node < C * C and (dx ~= 0 or dy ~= 0) and abs(dx) <= 1 and abs(dy) <= 1 then
\t\tlocal open
"""),
        ("""\tend
\tlocal vk = grid(st, k) --[[@as integer[] ]]
\tlocal zk, links = st.z[k], st.links[k]
""",
         """\tend
\tlocal vk = localGrid or grid(st, k) --[[@as integer[] ]]
\tlocal zk, links = st.z[k], st.links[k]
"""),
        ("""\t\t\tif entry % 16 - 8 == dx and floor(entry / 16) % 16 - 8 == dy then
\t\t\t\tlocal vt = grid(st, tk) --[[@as integer[] ]]
\t\t\t\tlocal layer = floor(entry / 256) % 64 - 1
""",
         """\t\t\tif entry % 16 - 8 == dx and floor(entry / 16) % 16 - 8 == dy then
\t\t\t\tlocal vt = localGrid or grid(st, tk) --[[@as integer[] ]]
\t\t\t\tlocal layer = floor(entry / 256) % 64 - 1
"""),
        ("""\t\t\t\tthen
\t\t\t\t\tlocal distance = math.sqrt((entry % 16 - 8) ^ 2 + (floor(entry / 16) % 16 - 8) ^ 2) * st.cs
\t\t\t\t\tif not steep or entry >= FREE or steep(vk, zk, node, vt, st.z[tk], v, distance) then
\t\t\t\t\t\tcount = count + 1
""",
         """\t\t\t\tthen
\t\t\t\t\tif not steep or entry >= FREE or steep(vk, zk, node, vt, st.z[tk], v, sqrt(dx * dx + dy * dy) * st.cs) then
\t\t\t\t\t\tcount = count + 1
"""),
        ("""\tend
\treturn count
end
""",
         """\tend
\treturn count
end

-- Passage refinement asks for all eight water-permitted walking directions
-- at each expansion. On a directed tile, group the links in one pass. Emit
-- the same dx/dy order as neighbours(), base first and links in bake order.
-- Tile boundaries and legacy slope checks continue through neighbours().
local walkOrder = { 7, 1, 6, 3, 2, 5, 0, 4 }
local linkDirection = {}
for d = 0, 7 do linkDirection[136 + DX[d] + DY[d] * 16] = d end
local function localWalks(st, k, node, x, y, head, following, emit)
\tlocal C = st.C
\tlocal lx, ly = x % C, y % C
\tif st.fmt ~= 4 or st.steep or lx == 0 or ly == 0 or lx == C - 1 or ly == C - 1 then return false end
\tlocal val = grid(st, k)
\tif not val then return false end
\tlocal z, at = st.z[k], st.at[k]
\tlocal i = node + 1
\tlocal directions = node < C * C and hasDirection[st.moves[k][i]]
\tlocal links = st.links[k][i]
\tif links then
\t\tfor j = #links, 1, -1 do
\t\t\tlocal d = linkDirection[links[j] % 256]
\t\t\tif d then following[j], head[d] = head[d], j end
\t\tend
\tend
\tlocal cell = lx * C + ly
\tfor index = 1, 8 do
\t\tlocal d = walkOrder[index]
\t\tlocal dx, dy = DX[d], DY[d]
\t\tlocal target = cell + dx * C + dy
\t\tif directions and directions[d] then emit(dx, dy, k, target, 0) end
\t\tlocal j = head[d]
\t\tif j then
\t\t\thead[d] = nil
\t\t\twhile j do
\t\t\t\tlocal entry = links[j]
\t\t\t\tlocal cost = floor(entry / 16384) % 4096
\t\t\t\tif cost == 0 or floor(entry / WALK) % 2 == 1 then
\t\t\t\t\tlocal to = surface(st, k, target, floor(entry / 256) % 64 - 1, z[i], val, z, at)
\t\t\t\t\tif to then emit(dx, dy, k, to, cost) end
\t\t\t\tend
\t\t\t\tj = following[j]
\t\t\tend
\t\tend
\tend
\treturn true
end
"""),
        ("""\tneighbours = neighbours,
\tHold = Hold,
""",
         """\tneighbours = neighbours,
\tlocalWalks = localWalks,
\tHold = Hold,
"""),
        ("""\tOPPOSITE = OPPOSITE,
}
""",
         """\tOPPOSITE = OPPOSITE,
\toutgoing = outgoing,
\thasDirection = hasDirection,
}
"""),
    ))


def patch_jobs(text):
    return _apply_routing_changes(_base_jobs(text), (
        ("""-- Modified 2026-12-03: opt-in combat slices use Path.combatBudget; retain cancellation and shared deadlines.
---@class SPFNamespace
""",
         """-- Modified 2026-12-03: opt-in combat slices use Path.combatBudget; retain cancellation and shared deadlines.
-- Modified 2026-12-23: bound optional marker work and yield to active searches.
---@class SPFNamespace
"""),
        ("""
pump = function()
""",
         """
-- A marker may borrow two idle frames. Its callback shares its deadline.
function Path.MarkerIdle()
\treturn #queue == 0
end

pump = function()
"""),
        ("""\t\tlocal first = queue[1]
\t\tif first and not first.front and not first.draw then
""",
         """\t\tlocal first = queue[1]
\t\tlocal owner = first and (first.owner or first)
\t\tif owner and owner.markerDeadline and (combat or #queue > 1 or Path.work.frames >= owner.markerDeadline) then
\t\t\tPath.Cancel(owner)
\t\t\tfirst = queue[1]
\t\tend
\t\tif first and not first.front and not first.draw then
"""),
    ))
