// Hide flash messages after 4 seconds
document.querySelectorAll(".message").forEach(function (msg) {
  setTimeout(function () { msg.style.display = "none"; }, 4000);
});
