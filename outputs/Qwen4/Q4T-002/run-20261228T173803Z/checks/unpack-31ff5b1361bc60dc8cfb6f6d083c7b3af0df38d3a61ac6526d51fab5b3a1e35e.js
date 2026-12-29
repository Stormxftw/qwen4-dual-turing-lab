function unpack(s) {
  let i = 0;
  let result = '';
  while (i < s.length) {
    if (i + 1 >= s.length || s[i] < '1' || s[i] > '9') return null;
    const count = s.charCodeAt(i) - 48;
    let repeat;
    if (i + 2 < s.length && s[i + 1] >= '0' && s[i + 1] <= '9') {
      repeat = count * 10 + (s.charCodeAt(i + 1) - 48);
      i += 2;
    } else {
      repeat = count;
      i += 1;
    }
    if (i >= s.length || s[i] < 'a' || s[i] > 'z') return null;
    result += s[i].repeat(repeat);
    i += 1;
  }
  return result;
}