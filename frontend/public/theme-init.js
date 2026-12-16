// Sets the theme before the first paint so a dark page never flashes white.
try {
  var t = localStorage.getItem("parakh-theme");
  if (location.pathname === "/") t = "stone";
  else if (t !== "stone" && t !== "paper") t = matchMedia("(prefers-color-scheme: dark)").matches ? "stone" : "paper";
  document.documentElement.dataset.theme = t;
} catch (e) {}
