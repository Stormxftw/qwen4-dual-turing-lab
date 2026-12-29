function minCoins(coins, total) {
  const dp = new Array(total + 1).fill(Infinity);
  dp[0] = 0;
  for (let i = 1; i <= total; i++) {
    for (let j = 0; j < coins.length; j++) {
      if (coins[j] <= i && dp[i - coins[j]] + 1 < dp[i]) {
        dp[i] = dp[i - coins[j]] + 1;
      }
    }
  }
  return dp[total] === Infinity ? -1 : dp[total];
}