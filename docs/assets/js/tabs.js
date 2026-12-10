let tabCount = 0;

function groupTabSet(tabSet) {
  const setName = "tabs-set-" + Math.random().toString(36).slice(2, 9);

  const root = document.createElement("section");
  root.className = "tabs-set";

  const labels = document.createElement("div");
  labels.className = "tabs-labels";
  root.appendChild(labels);

  const panels = document.createElement("div");
  panels.className = "tabs-panels";
  root.appendChild(panels);

  for (let i = 0; i < tabSet.length; i++) {
    const tabId = "tab-" + (++tabCount);
    const label = tabSet[i].querySelector("label");
    label.setAttribute("for", tabId);
    labels.appendChild(label);
    const radio = tabSet[i].querySelector("input[type=radio]");
    radio.setAttribute("id", tabId);
    radio.setAttribute("name", setName);
  }

  tabSet[0].parentNode.insertBefore(root, tabSet[0]);
  for (let i = 0; i < tabSet.length; i++) {
    panels.appendChild(tabSet[i]);
    tabSet[i].className = "tabs-panel"
  }

  // Select the first tab by default
  if (root.querySelectorAll("input[type=radio]:checked").length === 0) {
    const firstRadio = root.querySelector("input[type=radio]");
    if (firstRadio) {
      firstRadio.checked = true;
    }
  }
}

function groupTabSets() {
  const firstTabs = document.querySelectorAll(":not(.tab) + .tab");
  for (let i = 0; i < firstTabs.length; i++) {
    const tabSet = [firstTabs[i]];
    let next = firstTabs[i].nextElementSibling;
    while (next && next.matches(".tab:not([data-new])")) {
      tabSet.push(next);
      next = next.nextElementSibling;
    }
    groupTabSet(tabSet)
  }
}

export function ready() {
  groupTabSets();
}