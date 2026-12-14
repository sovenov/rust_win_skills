"use strict";
// The fixture models UI transitions only. It never starts a transfer.
const theme = document.querySelector("#theme");
const action = document.querySelector("#action");
let paused = false;
theme.addEventListener("click", () => {
  const dark = document.documentElement.classList.toggle("dark");
  theme.textContent = dark ? "Light theme" : "Dark theme";
});
action.addEventListener("click", () => {
  paused = !paused;
  action.textContent = paused ? "Resume" : "Pause";
  document.querySelector("#status").textContent = paused ? "Paused" : "Sending";
  document.querySelector("#destination").textContent = paused ? "Paused · Archive" : "Sending to Archive";
});
