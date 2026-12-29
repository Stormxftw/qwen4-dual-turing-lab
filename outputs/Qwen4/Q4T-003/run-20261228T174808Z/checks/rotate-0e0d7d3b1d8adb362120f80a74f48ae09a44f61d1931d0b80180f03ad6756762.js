function rotate(grid) {
  if (!grid || grid.length === 0 || grid[0].length === 0) return [];
  var rows = grid.length;
  var cols = grid[0].length;
  var result = [];
  for (var c = 0; c < cols; c++) {
    var row = [];
    for (var r = rows - 1; r >= 0; r--) {
      row.push(grid[r][c]);
    }
    result.push(row);
  }
  return result;
}