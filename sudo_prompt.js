const passwordInput = document.getElementById("password");
const errorMsg = document.getElementById("error-msg");

document.getElementById("btn-run").addEventListener("click", submitPassword);
document.getElementById("btn-cancel").addEventListener("click", cancel);

passwordInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") submitPassword();
  if (e.key === "Escape") cancel();
});

function submitPassword() {
  const password = passwordInput.value;
  if (!password) {
    errorMsg.style.display = "block";
    return;
  }
  errorMsg.style.display = "none";

  chrome.runtime.sendMessage(
    { type: "sudo-password-submitted", password },
    () => window.close()
  );
}

function cancel() {
  chrome.runtime.sendMessage({ type: "sudo-cancelled" }, () => window.close());
}