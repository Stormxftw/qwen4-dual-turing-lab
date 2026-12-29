function unpack(s) {
  let i = 0;
  let result = '';
  while (i < s.length) {
    if (i + 1 >= s.length || s[i] < '1' || s[i] > '9') return null;
    let count = s.charCodeAt(i) - 48;
    if (i + 2 < s.length && s[i + 1] >= '0' && s[i + 1] <= '9') {
      count = count * 10 + (s.charCodeAt(i + 1) - 48);
      i += 2;
    } else {
      i += 1;
    }
    if (i >= s.length || s[i] < 'a' || s[i] > 'z') return null;
    for (let j = 0; j < count; j++) result += s[i];
    i += 1;
  }
  return result;
}