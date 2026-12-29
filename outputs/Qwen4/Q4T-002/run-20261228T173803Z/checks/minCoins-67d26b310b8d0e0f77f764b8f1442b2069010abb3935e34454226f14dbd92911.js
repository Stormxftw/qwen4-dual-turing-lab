function minCoins(coins, total) {
  const dp = new Array(total + 1).fill(Infinity);
  dp[0] = 0;
  for (let amount = 1; amount <= total; amount++) {
    for (let i = 0; i < coins.length; i++) {
      const coin = coins[i];
      if (coin <= amount && dp[amount - coin] + 1 < dp[amount]) {
        dp[amount] = dp[amount - coin] + 1;
      }
    }
  }
  return dp[total] === Infinity ? -1 : dp[total];
}