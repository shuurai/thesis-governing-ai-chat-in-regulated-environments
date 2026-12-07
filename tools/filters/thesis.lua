--[[
thesis.lua — Pandoc Lua filter for the thesis build.

  * **[YOU WRITE]**, **[EXPERIMENT REQUIRED]**, **[DATA / SOURCE NEEDED]**
      draft: rendered as coloured tags (LaTeX) / left as-is (other formats)
      final: the build fails while any remain (unless -M allow-markers=true)

  * ::: guide ... :::  (fenced div)
      draft: rendered as small grey "guide" text, clearly separated from prose
      final: removed

Mode comes from metadata: -M mode=draft|final  (default draft).
Works with pandoc 2.9+ and 3.x.
]]

local mode = "draft"
local allow_markers = false
local open_markers = {}

local MARKERS = {
  ["YOU WRITE"] = "todowrite",
  ["EXPERIMENT REQUIRED"] = "todoexp",
  ["DATA / SOURCE NEEDED"] = "tododata",
}

local function meta_to_string(v)
  if v == nil then return nil end
  if type(v) == "boolean" then return tostring(v) end
  return pandoc.utils.stringify(v)
end

local function latex_escape(s)
  return (s:gsub("[\\&%%#_{}$]", function(c)
    if c == "\\" then return "\\textbackslash{}" end
    return "\\" .. c
  end))
end

local function read_meta(m)
  mode = meta_to_string(m.mode) or "draft"
  allow_markers = (meta_to_string(m["allow-markers"]) == "true")
  -- Title page: affiliation and role under the author's name (LaTeX only;
  -- the PDF's author metadata keeps just the name).
  if FORMAT:match("latex") and m.author then
    local extra = {}
    for _, key in ipairs({ "affiliation", "role" }) do
      local v = meta_to_string(m[key])
      if v and v ~= "" then
        table.insert(extra, "\\\\[0.4em]{\\small " .. latex_escape(v) .. "}")
      end
    end
    if #extra > 0 then
      local inl = { pandoc.Str(meta_to_string(m.author)) }
      table.insert(inl, pandoc.RawInline("latex", table.concat(extra)))
      m.author = pandoc.MetaInlines(inl)
      if not m["author-meta"] then m["author-meta"] = meta_to_string(m.author) end
      return m
    end
  end
end

local function is_latex()
  return FORMAT:match("latex") ~= nil
end

local function strong(el)
  local inner = pandoc.utils.stringify(el):match("^%[(.+)%]$")
  if not inner or not MARKERS[inner] then return nil end
  table.insert(open_markers, inner)
  if is_latex() then
    return pandoc.RawInline("latex",
      "\\thesismarker{" .. MARKERS[inner] .. "}{" .. inner .. "}")
  end
  return nil
end

local function div(el)
  if not el.classes:includes("guide") then return nil end
  if mode == "final" then return {} end
  if is_latex() then
    local out = { pandoc.RawBlock("latex", "\\begin{thesisguide}") }
    for _, b in ipairs(el.content) do table.insert(out, b) end
    table.insert(out, pandoc.RawBlock("latex", "\\end{thesisguide}"))
    return out
  end
  return nil
end

local function check(doc)
  if mode == "final" and #open_markers > 0 and not allow_markers then
    local counts = {}
    for _, m in ipairs(open_markers) do counts[m] = (counts[m] or 0) + 1 end
    local parts = {}
    for k, n in pairs(counts) do table.insert(parts, n .. "x [" .. k .. "]") end
    error("final build blocked: open markers remain (" .. table.concat(parts, ", ") ..
          "). Run `make status` to see where, or build with --allow-markers.")
  end
  io.stderr:write(string.format("thesis.lua: mode=%s, open markers=%d\n", mode, #open_markers))
  return doc
end

return {
  { Meta = read_meta },
  { Strong = strong, Div = div },
  { Pandoc = check },
}
