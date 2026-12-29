function rotate(grid) {
  if (!grid || grid.length === 0 || grid[0].length === 0) return [];
  const rows = grid.length;
  const cols = grid[0].length;
  const result = [];
  for (let c = 0; c < cols; c++) {
    const row = [];
    for (let r = rows - 1; r >= 0; r--) {
      row.push(grid[r][c]);
    }
    result.push(row);
  }
  return result;
}