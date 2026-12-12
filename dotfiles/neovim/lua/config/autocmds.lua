-- GreatyISO Neovim Autocmds
-- Automatic commands

local autocmd = vim.api.nvim_create_autocmd
local augroup = vim.api.nvim_create_augroup

-- Highlight on yank
augroup("YankHighlight", { clear = true })
autocmd("TextYankPost", {
  group = "YankHighlight",
  callback = function()
    vim.highlight.on_yank({ higroup = "IncSearch", timeout = 200 })
  end,
})

-- Remove trailing whitespace on save
augroup("TrimWhitespace", { clear = true })
autocmd("BufWritePre", {
  group = "TrimWhitespace",
  pattern = "*",
  command = [[%s/\s\+$//e]],
})

-- Auto create dir when saving
augroup("AutoCreateDir", { clear = true })
autocmd("BufWritePre", {
  group = "AutoCreateDir",
  callback = function(event)
    if event.match:match("^%w%w+://") then return end
    local file = vim.loop.fs_realpath(event.match) or event.match
    vim.fn.mkdir(vim.fn.fnamemodify(file, ":p:h"), "p")
  end,
})

-- Restore cursor position
augroup("RestoreCursor", { clear = true })
autocmd("BufReadPost", {
  group = "RestoreCursor",
  callback = function()
    local mark = vim.api.nvim_buf_get_mark(0, '"')
    local lcount = vim.api.nvim_buf_line_count(0)
    if mark[1] > 0 and mark[1] <= lcount then
      pcall(vim.api.nvim_win_set_cursor, 0, mark)
    end
  end,
})

-- Close certain filetypes with q
augroup("CloseWithQ", { clear = true })
autocmd("FileType", {
  group = "CloseWithQ",
  pattern = { "help", "man", "qf", "lspinfo", "checkhealth", "neotest-output", "neotest-summary", "tsplayground", "dap-float", "notify", "noice" },
  callback = function(event)
    vim.bo[event.buf].buflisted = false
    vim.keymap.set("n", "q", "<cmd>close<CR>", { buffer = event.buf, silent = true })
  end,
})

-- Wrap and spell check for text files
augroup("WrapText", { clear = true })
autocmd("FileType", {
  group = "WrapText",
  pattern = { "gitcommit", "markdown", "text", "plaintex", "tex" },
  callback = function()
    vim.opt_local.wrap = true
    vim.opt_local.spell = true
    vim.opt_local.linebreak = true
  end,
})

-- Large file optimizations
augroup("LargeFile", { clear = true })
autocmd("BufReadPre", {
  group = "LargeFile",
  callback = function(event)
    local ok, stats = pcall(vim.loop.fs_stat, event.match)
    if ok and stats and stats.size > 10 * 1024 * 1024 then -- 10MB
      vim.b.large_file = true
      vim.opt_local.syntax = "off"
      vim.opt_local.swapfile = false
      vim.opt_local.undofile = false
      vim.opt_local.breakindent = false
      vim.opt_local.foldmethod = "manual"
      vim.opt_local.cursorline = false
      vim.opt_local.relativenumber = false
      vim.opt_local.colorcolumn = ""
      vim.cmd("syntax off")
      vim.cmd("filetype off")
    end
  end,
})

-- Auto format on save
augroup("AutoFormat", { clear = true })
autocmd("BufWritePre", {
  group = "AutoFormat",
  pattern = "*",
  callback = function()
    if vim.g.autoformat_enabled then
      vim.lsp.buf.format({ async = false, timeout_ms = 2000 })
    end
  end,
})

-- Terminal settings
augroup("TerminalSettings", { clear = true })
autocmd("TermOpen", {
  group = "TerminalSettings",
  callback = function()
    vim.opt_local.number = false
    vim.opt_local.relativenumber = false
    vim.opt_local.signcolumn = "no"
    vim.cmd("startinsert")
  end,
})

-- Check if file changed outside
augroup("CheckOutsideChanges", { clear = true })
autocmd({ "FocusGained", "TermClose", "TermLeave" }, {
  group = "CheckOutsideChanges",
  command = "checktime",
})

-- Resize splits when window resized
augroup("ResizeSplits", { clear = true })
autocmd("VimResized", {
  group = "ResizeSplits",
  command = "wincmd =",
})

-- Disable auto-comment on new line
augroup("DisableAutoComment", { clear = true })
autocmd("FileType", {
  group = "DisableAutoComment",
  pattern = "*",
  command = "setlocal formatoptions-=c formatoptions-=r formatoptions-=o",
})

-- Set filetype for specific patterns
augroup("FileTypePatterns", { clear = true })
autocmd({ "BufNewFile", "BufRead" }, {
  group = "FileTypePatterns",
  pattern = { "*.tf", "*.tfvars" },
  command = "setfiletype terraform",
})
autocmd({ "BufNewFile", "BufRead" }, {
  group = "FileTypePatterns",
  pattern = { "*.hcl" },
  command = "setfiletype hcl",
})
autocmd({ "BufNewFile", "BufRead" }, {
  group = "FileTypePatterns",
  pattern = { "*.yml", "*.yaml" },
  callback = function()
    if vim.fn.search("^\\s*kind:", "nw") > 0 then
      vim.bo.filetype = "yaml.kubernetes"
    end
  end,
})