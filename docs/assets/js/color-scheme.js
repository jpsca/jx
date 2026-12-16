if ("colorScheme" in localStorage) {
  document.documentElement.classList.remove("light", "dark", "system");
  document.documentElement.classList.add(localStorage.colorScheme);
}
function ready() {
  const currentScheme = document.documentElement.classList.contains("dark")
    ? "dark" : (document.documentElement.classList.contains("light") ? "light" : "system");

  document.querySelectorAll(".color-scheme button").forEach(button => {
    button.addEventListener("click", function (e) {
      e.preventDefault();
      const next = button.dataset.next;
      document.documentElement.classList.remove("light", "dark", "system");
      document.documentElement.classList.add(next);
      localStorage.colorScheme = next;
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  ready();
});
