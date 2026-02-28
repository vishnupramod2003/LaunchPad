import re

# Read JS backup
with open('js_backup.txt', 'r', encoding='utf-8') as f:
    js_content = f.read()

# Read company8.html
with open(r'd:\GIT\Launchpad-dev\pages\templates\pages\company8.html', 'r', encoding='utf-8') as f:
    html = f.read()

sidebar_html = """{% block sidebar %}
<aside id="sidebar" class="sidebar">
  <div class="h-[73px] flex items-center w-full" style="padding-left: 40px; border-bottom: 1px solid var(--border-color);">
    <i class="fas fa-rocket text-indigo-400 text-2xl flex-shrink-0 flex items-center justify-center" style="width: 24px;"></i>
    <h3 class="menu-text text-lg font-bold text-indigo-400 tracking-wide" style="margin-left: 16px; white-space: nowrap;">Recruiter</h3>
  </div>

  <ul class="sidebar-menu p-4">
    <li>
      <a href="#" class="active" data-tab="dashboard" data-tooltip="Dashboard">
        <i class="fas fa-home"></i>
        <span class="menu-text">Dashboard</span>
      </a>
    </li>
    <li>
      <a href="#" data-tab="recruitment" data-tooltip="Recruitment Drives">
        <i class="fas fa-bullhorn"></i>
        <span class="menu-text">Recruitment Drives</span>
      </a>
    </li>
    <li>
      <a href="#" data-tab="candidates" data-tooltip="Candidate Management">
        <i class="fas fa-users"></i>
        <span class="menu-text">Candidate Management</span>
      </a>
    </li>
    <li>
      <a href="#" data-tab="offers" data-tooltip="Offer Letters">
        <i class="fas fa-file-contract"></i>
        <span class="menu-text">Offer Letters</span>
      </a>
    </li>
    <li>
      <a href="#" data-tab="communication" data-tooltip="Communication">
        <i class="fas fa-comments"></i>
        <span class="menu-text">Communication</span>
      </a>
    </li>
    <li>
      <a href="#" data-tab="analytics" data-tooltip="Analytics">
        <i class="fas fa-chart-bar"></i>
        <span class="menu-text">Analytics</span>
      </a>
    </li>
  </ul>
</aside>
{% endblock %}"""

html = re.sub(r'{% block sidebar %}.*?{% endblock %}', sidebar_html, html, flags=re.DOTALL)

js_block = "{% block extra_js %}\n" + js_content + "\n{% endblock %}"
html = re.sub(r'{% block extra_js %}.*?{% endblock %}', js_block, html, flags=re.DOTALL)

# Also fix the missing closing div for content. No, look at company8 html:
# I need to make sure the tab contents are inside the content block!
# Let's save the file.

with open(r'd:\GIT\Launchpad-dev\pages\templates\pages\company8.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Done")
