-- Links to a rendered markdown file go to its PDF in this folder, other relative links back to the repo.
local rendered = {}
for name in string.gmatch(os.getenv("RENDERED") or "", "%S+") do rendered[name] = true end

function Link(el)
  local t = el.target
  if t:match("^%a+:") or t:match("^#") then return el end
  local path, anchor = t:match("^([^#]*)(#?.*)$")
  local base = path:match("([^/]+)%.md$")
  if base and rendered[base] then
    el.target = base .. ".pdf"
  else
    el.target = "../" .. path .. anchor
  end
  return el
end

-- Column widths from the content: at least the longest word, at most a long phrase.
local function longest_word(s)
  local m = 0
  for w in s:gmatch("%S+") do if #w > m then m = #w end end
  return m
end

function Table(el)
  local n = #el.widths
  local need = {}
  for i = 1, n do need[i] = 1 end
  local function look(cells)
    for i, cell in ipairs(cells) do
      local s = pandoc.utils.stringify(cell)
      need[i] = math.max(need[i], longest_word(s) + 1, math.min(#s, 60))
    end
  end
  look(el.headers)
  for _, row in ipairs(el.rows) do look(row) end
  local total = 0
  for i = 1, n do total = total + need[i] end
  for i = 1, n do el.widths[i] = 0.98 * need[i] / total end
  return el
end

-- The "As PDF: ..." pointer only makes sense in the markdown.
function Para(el)
  if pandoc.utils.stringify(el):match("^As PDF:") then return {} end
  return el
end
