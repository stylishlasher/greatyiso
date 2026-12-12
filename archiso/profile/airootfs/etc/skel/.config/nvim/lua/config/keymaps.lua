-- GreatyISO Neovim Keymaps
-- Custom key bindings

local map = vim.keymap.set
local opts = { noremap = true, silent = true }

-- Better window navigation
map("n", "<C-h>", "<C-w>h", opts)
map("n", "<C-j>", "<C-w>j", opts)
map("n", "<C-k>", "<C-w>k", opts)
map("n", "<C-l>", "<C-w>l", opts)

-- Resize windows
map("n", "<C-Up>", ":resize +2<CR>", opts)
map("n", "<C-Down>", ":resize -2<CR>", opts)
map("n", "<C-Left>", ":vertical resize -2<CR>", opts)
map("n", "<C-Right>", ":vertical resize +2<CR>", opts)

-- Move lines
map("n", "<A-j>", ":m .+1<CR>==", opts)
map("n", "<A-k>", ":m .-2<CR>==", opts)
map("v", "<A-j>", ":m '>+1<CR>gv=gv", opts)
map("v", "<A-k>", ":m '<-2<CR>gv=gv", opts)

-- Better indenting in visual mode
map("v", "<", "<gv", opts)
map("v", ">", ">gv", opts)

-- Clear search highlight
map("n", "<Esc>", ":nohlsearch<CR>", opts)

-- Save file
map({ "n", "i", "v" }, "<C-s>", "<cmd>w<CR>", opts)

-- Quit
map("n", "<C-q>", "<cmd>q<CR>", opts)

-- Buffer navigation
map("n", "<S-h>", "<cmd>bprevious<CR>", opts)
map("n", "<S-l>", "<cmd>bnext<CR>", opts)
map("n", "<leader>bd", "<cmd>bdelete<CR>", opts)
map("n", "<leader>bD", "<cmd>bdelete!<CR>", opts)

-- Tab navigation
map("n", "<leader>tn", "<cmd>tabnew<CR>", opts)
map("n", "<leader>tc", "<cmd>tabclose<CR>", opts)
map("n", "<leader>to", "<cmd>tabonly<CR>", opts)

-- File explorer
map("n", "<leader>e", "<cmd>Neotree toggle<CR>", opts)

-- Telescope
map("n", "<leader>ff", "<cmd>Telescope find_files<CR>", opts)
map("n", "<leader>fg", "<cmd>Telescope live_grep<CR>", opts)
map("n", "<leader>fb", "<cmd>Telescope buffers<CR>", opts)
map("n", "<leader>fh", "<cmd>Telescope help_tags<CR>", opts)
map("n", "<leader>fr", "<cmd>Telescope oldfiles<CR>", opts)
map("n", "<leader>fc", "<cmd>Telescope commands<CR>", opts)
map("n", "<leader>fk", "<cmd>Telescope keymaps<CR>", opts)

-- Git
map("n", "<leader>gg", "<cmd>LazyGit<CR>", opts)
map("n", "<leader>gs", "<cmd>Telescope git_status<CR>", opts)
map("n", "<leader>gc", "<cmd>Telescope git_commits<CR>", opts)
map("n", "<leader>gb", "<cmd>Telescope git_branches<CR>", opts)

-- LSP
map("n", "gd", "<cmd>Telescope lsp_definitions<CR>", opts)
map("n", "gr", "<cmd>Telescope lsp_references<CR>", opts)
map("n", "gi", "<cmd>Telescope lsp_implementations<CR>", opts)
map("n", "gt", "<cmd>Telescope lsp_type_definitions<CR>", opts)
map("n", "<leader>ca", "<cmd>lua vim.lsp.buf.code_action()<CR>", opts)
map("n", "<leader>rn", "<cmd>lua vim.lsp.buf.rename()<CR>", opts)
map("n", "K", "<cmd>lua vim.lsp.buf.hover()<CR>", opts)
map("n", "<leader>d", "<cmd>lua vim.diagnostic.open_float()<CR>", opts)
map("n", "[d", "<cmd>lua vim.diagnostic.goto_prev()<CR>", opts)
map("n", "]d", "<cmd>lua vim.diagnostic.goto_next()<CR>", opts)

-- Format
map({ "n", "v" }, "<leader>f", "<cmd>lua vim.lsp.buf.format({ async = true })<CR>", opts)

-- Terminal
map("n", "<leader>tt", "<cmd>ToggleTerm<CR>", opts)
map("t", "<Esc>", "<C-\\><C-n>", opts)

-- Lazygit
map("n", "<leader>gg", "<cmd>LazyGit<CR>", opts)

-- Trouble
map("n", "<leader>xx", "<cmd>TroubleToggle<CR>", opts)
map("n", "<leader>xw", "<cmd>TroubleToggle workspace_diagnostics<CR>", opts)
map("n", "<leader>xd", "<cmd>TroubleToggle document_diagnostics<CR>", opts)
map("n", "<leader>xq", "<cmd>TroubleToggle quickfix<CR>", opts)
map("n", "<leader>xl", "<cmd>TroubleToggle loclist<CR>", opts)

-- Which-key
map("n", "<leader>?", "<cmd>WhichKey<CR>", opts)

-- Sessions
map("n", "<leader>qs", "<cmd>SessionSave<CR>", opts)
map("n", "<leader>ql", "<cmd>SessionLoad<CR>", opts)

-- Better paste
map("v", "p", '"_dP', opts)

-- Center screen on jumps
map("n", "<C-d>", "<C-d>zz", opts)
map("n", "<C-u>", "<C-u>zz", opts)
map("n", "n", "nzzzv", opts)
map("n", "N", "Nzzzv", opts)

-- Join lines
map("n", "J", "mzJ`z", opts)

-- Quickfix
map("n", "<leader>q", "<cmd>copen<CR>", opts)
map("n", "<leader>Q", "<cmd>cclose<CR>", opts)
map("n", "[q", "<cmd>cprev<CR>", opts)
map("n", "]q", "<cmd>cnext<CR>", opts)

-- Loclist
map("n", "<leader>l", "<cmd>lopen<CR>", opts)
map("n", "<leader>L", "<cmd>lclose<CR>", opts)