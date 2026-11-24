const DAY = 24 * 60 * 60 * 1000;

export function formatPrice(price) {
  return price.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
}

export function humanizeListedDate(listedDate) {
  const days = Math.floor((Date.now() - Date.parse(listedDate)) / DAY);
  if (days < 1) return "today";
  if (days === 1) return "1 day";
  if (days < 5 * 7) {
    const weeks = Math.floor(days / 7);
    return `${weeks} week${weeks === 1 ? "" : "s"}`;
  }
  if (days < 365) {
    const months = Math.floor(days / 30);
    return `${months} month${months === 1 ? "" : "s"}`;
  }
  const years = Math.floor(days / 365);
  return `${years} year${years === 1 ? "" : "s"}`;
}
