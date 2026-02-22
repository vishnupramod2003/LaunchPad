document.addEventListener('DOMContentLoaded', () => {
  const toggleButton = document.getElementById('theme-toggle');
  const body = document.body;

  // Check for saved theme in localStorage
  const savedTheme = localStorage.getItem('theme');
  if (savedTheme === 'light') {
    body.classList.add('light-mode');
    toggleButton.textContent = '☀️';
  } else {
    toggleButton.textContent = '🌙';
  }

  // Toggle theme on button click
  toggleButton.addEventListener('click', () => {
    body.classList.toggle('light-mode');
    if (body.classList.contains('light-mode')) {
      toggleButton.textContent = '☀️';
      localStorage.setItem('theme', 'light');
    } else {
      toggleButton.textContent = '🌙';
      localStorage.setItem('theme', 'dark');
    }
  });
});