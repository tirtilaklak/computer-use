"use strict"

;(() => {
  const $ = id => document.getElementById(id)
  const {models, tasks} = JSON.parse($("catalog").textContent)
  const {format, lookup, counts, compare, checkPractice, spotlight, practice} = Review
  const source = $("dataset").href.replace("/tree/", "/raw/") + "/metadata/"
  const bands = {Z: "Zero", P: "Partial", F: "Full"}
  const unit = (n, singular, plural = singular + "s") => n === 1 ? singular : plural
  const action = keep => keep ? "Keep" : "Leave out"
  const findTask = id => lookup(String(id), tasks)
  const list = document.querySelectorAll.bind(document)
  const ruleNames = [
    "model labels with full credit beside the actions",
    "distinct records with full credit beside the actions",
    "model labels with published full credit"
  ]
  let minimum = 1
  let start = 1
  let selected = findTask(64)
  let question = 0
  let answers = []

  // All calculations share one set of nine source rows per task.
  function setup() {
    $("minimum").innerHTML = models.map((_, i) =>
      `<label><input type="radio" name="minimum" value="${i + 1}"><span>${i + 1}</span></label>`
    ).join("")
    $("minimum").addEventListener("change", event => {
      minimum = Number(event.target.value)
      setCustom()
    })
    for (const button of list("[data-start]")) {
      button.addEventListener("click", () => {
        start = Number(button.dataset.start)
        setCustom()
      })
    }
    $("available").innerHTML = tasks.map(t => `<option value="${format(t.id)}"></option>`).join("")
    $("picks").innerHTML = "Examples " + spotlight.map(id =>
      `<a href="#inspect/${format(id)}" aria-label="Inspect task ${format(id)}">${format(id)}</a>`
    ).join("")
    $("find").addEventListener("submit", event => {
      event.preventDefault()
      const task = lookup($("task-id").value, tasks)
      if (!task) {
        findError()
        $("task-id").focus()
        $("task-id").select()
        return
      }
      if (task.id === selected.id) inspect(task)
      else location.hash = "inspect/" + format(task.id)
    })
    $("task-id").addEventListener("input", clearError)
    for (const [id, step] of [["prev", -1], ["next", 1]]) {
      $(id).addEventListener("click", () => {
        const task = tasks[tasks.indexOf(selected) + step]
        if (task) location.hash = "inspect/" + format(task.id)
      })
    }
    $("full").addEventListener("change", () => showRows(selected, "inspect-table", $("full").checked))
    $("practice-full").addEventListener("change", practiceRows)
    $("skip").addEventListener("click", e => {
      e.preventDefault()
      $("main").focus()
    })
    window.addEventListener("hashchange", () => route(true))
    route(false)
  }

  function route(focus) {
    const [key, value, preset] = location.hash.slice(1).split("/")
    const page = key === "practice" || key === "inspect" ? key : "compare"
    for (const link of list("[data-page]")) {
      const active = link.dataset.page === page
      if (active) link.setAttribute("aria-current", "page")
      else link.removeAttribute("aria-current")
      $(link.dataset.page + "-page").hidden = !active
    }
    if (page === "inspect") {
      if (preset === "two" || preset === "one") setPreset(preset)
      const task = value ? lookup(value, tasks) : selected
      inspect(task || selected)
      if (!task) findError()
    } else if (page === "practice") {
      drawPractice()
    } else {
      if (key === "one" || key === "two") setPreset(key)
      if (key === "compare" && /^[1-9]$/.test(value) && /^[012]$/.test(preset)) {
        minimum = Number(value)
        start = Number(preset)
      }
      comparison()
    }
    if (focus) {
      $(page + "-title").focus({preventScroll: true})
      window.scrollTo(0, 0)
    }
  }

  function setPreset(which) {
    minimum = which === "one" ? 1 : 2
    start = which === "one" ? 1 : 0
  }

  function setCustom() {
    // Reflect a changed rule without adding an entry for every keyboard step.
    const fragment = "#compare/" + minimum + "/" + start
    try {
      history.replaceState(null, "", fragment)
    } catch {
      // Some browsers restrict the History API for local files.
      location.replace(fragment)
    }
    comparison()
  }

  function current(element, active) {
    if (active) element.setAttribute("aria-current", "true")
    else element.removeAttribute("aria-current")
  }

  function comparison() {
    const {totals, enter, leave, both, neither} = compare(tasks, minimum, start)
    const changes = enter.length + leave.length
    $("goal").textContent = minimum === 1
      ? "For each task, find at least one browser recording that earned full credit."
      : `For each task, find at least ${minimum} different browser recordings that earned full credit.`
    current($("preset-one"), minimum === 1 && start === 1)
    current($("preset-two"), minimum === 2 && start === 0)
    for (const radio of list("[name=minimum]")) radio.checked = Number(radio.value) === minimum
    for (const button of list("[data-start]")) {
      const i = Number(button.dataset.start)
      const isStart = i === start
      button.setAttribute("aria-pressed", String(isStart))
      button.setAttribute("aria-label", `${totals[i]} tasks using ${ruleNames[i]}. ${isStart ? "Starting list" : "Set as start"}`)
      button.querySelector("b").textContent = totals[i]
      button.querySelector("span").textContent = isStart ? "Starting list" : "Set as start"
    }
    $("review-total").textContent = totals[3]
    $("rule-note").textContent = [
      "The starting list counts full-credit model labels beside the actions. The review list counts distinct records with published full credit.",
      "Both lists count each recording once. The starting list uses the score beside the actions. The review list uses the published score.",
      "Both lists use the published score. The starting list counts full-credit labels. The review list counts each full-credit recording once."
    ][start]
    $("net").textContent = `${totals[start]} → ${totals[3]} tasks`
    $("changes-title").textContent = changes === 0 ? "No tasks change" :
      `${changes} ${unit(changes, "task changes", "tasks change")}`
    drawList("enter", enter)
    drawList("leave", leave)
    $("overlap").textContent = `${both} ${unit(both, "task appears", "tasks appear")} on both lists. ${neither} appear on neither.`
    $("announcement").textContent = `Minimum ${minimum}. Starting list ${totals[start]} tasks. Review list ${totals[3]} tasks. ${enter.length} added and ${leave.length} removed.`
  }

  function drawList(name, rows) {
    const entering = name === "enter"
    const verb = entering ? unit(rows.length, "enters", "enter") : unit(rows.length, "leaves", "leave")
    $(name + "-title").textContent = `${rows.length} ${verb}`
    $(name).innerHTML = rows.length ? rows.map(({id, before, after}) =>
      `<li><a href="#inspect/${format(id)}" aria-label="Inspect task ${format(id)}. Starting count ${before}. Review count ${after}.">
       <span>Task ${format(id)}</span><span class="transition">${before}<i aria-hidden="true">→</i>${after}</span>
       </a></li>`
    ).join("") : `<li class="empty">No tasks ${name} the list.</li>`
  }

  function findError() {
    $("task-id").setAttribute("aria-invalid", "true")
    $("find-error").textContent = "Choose an ID from the 300 tasks in this collection. Some numbers are missing."
    $("find-error").hidden = false
  }

  function clearError() {
    $("task-id").removeAttribute("aria-invalid")
    $("find-error").hidden = true
  }

  function showRows(task, destination, longNames) {
    const rows = models.map(({full, short}, i) => {
      const record = task.records[i]
      const shared = task.records.indexOf(record) !== task.records.lastIndexOf(record)
      const fragment = encodeURIComponent('"task_id": ' + task.id + ',')
      const url = source + full + ".jsonl#L" + task.line + ":~:text=" + fragment
      const credit = band => `<td><span class="credit ${band}">${bands[band]}</span></td>`
      const changed = task.beside[i] !== task.published[i]
      return `<tr class="${shared ? "shared" : ""} ${changed ? "changed" : ""}">
        <th scope="row" title="${full}">${longNames ? full : short}</th>
        ${credit(task.beside[i])}${credit(task.published[i])}
        <td><b>${record}</b>${shared ? ' <span class="same">shared</span>' : ""}</td>
        <td><a href="${url}" target="_blank" rel="noopener noreferrer"
          aria-label="Published metadata for ${full}, line ${task.line}, opens online">L${task.line} ↗</a></td>
        </tr>`
    }).join("")
    $(destination).innerHTML = `<table class="rows ${longNames ? "expanded" : ""}">
      <caption class="sr">Credit for task ${format(task.id)} by model and browser record</caption>
      <thead><tr><th scope="col">Model</th><th scope="col">Beside actions</th>
      <th scope="col">Published</th><th scope="col">Record</th><th scope="col">Source</th></tr></thead>
      <tbody>${rows}</tbody></table>`
  }

  // The five featured tasks illustrate different effects even when totals agree.
  const notes = {
    64: "Eight labels move from partial to full credit. The two Gemini Pro labels share record G, so those eight labels give you seven recordings.",
    90: "Only the two Gemini Pro labels earn full credit. Both point to record G.",
    89: "Gemma 4 26B moves from partial to full credit. Its record D gives you a second recording alongside the one the Gemini Pro labels share.",
    84: "Gemma 4 31B drops from full credit to zero. The Flash Lite row and the two Pro rows still give you two distinct full-credit recordings.",
    169: "Five labels move from partial to full credit. The Pro labels share record G, so those five labels give you four recordings."
  }

  function inspect(task) {
    selected = task
    clearError()
    const id = format(task.id)
    const url = "#inspect/" + id
    $("inspect-link").href = url
    $("task-id").value = id
    $("prev").disabled = task === tasks[0]
    $("next").disabled = task === tasks[tasks.length - 1]
    for (const a of list("#picks a")) current(a, a.getAttribute("href") === url)
    $("inspect-title").textContent = "Task " + id
    showRows(task, "inspect-table", $("full").checked)
    $("line-ref").innerHTML = sourceHint(task)
    const values = counts(task)
    const n = values[3]
    const keep = n >= minimum
    $("verdict").textContent = action(keep) + " task " + id
    $("verdict").className = keep ? "keep" : "out"
    $("ground").textContent = `${n} distinct ${unit(n, "record earns", "records earn")} full credit under the published score. You need ${minimum}.`
    $("inspect-presets").innerHTML = [1, 2].map(count =>
      `<a href="${url}/${count === 1 ? "one" : "two"}" ${count === minimum ? 'aria-current="true"' : ""}>Require ${count}</a>`
    ).join("")
    list(".small-matrix tbody td").forEach((cell, i) => {
      cell.textContent = values[i]
      cell.classList.toggle("baseline", i === start)
    })
    const gain = values[2] - values[0]
    const diff = Math.abs(gain)
    const scoreNote = gain === 0 ? "Both score columns have the same number of full-credit labels."
      : `The published scores give ${diff} ${gain > 0 ? "more" : "fewer"} ${unit(diff, "label")} full credit.`
    const recordNote = values[2] > n ? " Two of those labels share the same recording." : ""
    $("explain").textContent = notes[task.id] || scoreNote + recordNote
  }

  const feedback = {
    131: "Both Gemini Pro labels earn full credit for record G. The other seven labels earn partial credit. That leaves only one qualifying recording.",
    214: "Gemma 4 26B and Gemma 4 31B both move from partial to full credit. They point to different recordings, D and E.",
    123: "The two Pro labels share record G. Gemma 4 31B moves from partial to full credit on record E. That gives you two different recordings."
  }

  function sourceHint(task) {
    return `If a source link opens at the top of the metadata file, find line ${task.line} by searching for <code>"task_id": ${task.id},</code>`
  }

  function practiceRows() {
    const task = findTask(practice[question])
    showRows(task, "practice-table", $("practice-full").checked)
    $("practice-ref").innerHTML = sourceHint(task)
  }

  function drawPractice() {
    const id = practice[question]
    $("practice-title").textContent = "Practice with three tasks"
    $("practice-rows").textContent = "Task " + format(id)
    $("progress").textContent = `Task ${question + 1} of ${practice.length}`
    practiceRows()
    const result = answers[question]
    if (!result) {
      $("exercise").innerHTML = `
        <h2 id="prompt" tabindex="-1">Your decision</h2>
        <form id="choice" autocomplete="off">
          <fieldset>
            <legend>Include task ${format(id)} in the review?</legend>
            <label><input type="radio" name="choice" value="keep" required> Keep</label>
            <label><input type="radio" name="choice" value="leave"> Leave out</label>
          </fieldset>
          <button class="action" type="submit" id="commit" disabled>Check my decision</button>
        </form>
        <p class="guide">You can change your choice until you check it. Your answers stay in this tab and clear when you reload.</p>`
      $("choice").addEventListener("change", () => { $("commit").disabled = false })
      $("choice").addEventListener("submit", e => {
        e.preventDefault()
        if (answers[question]) return
        const answer = new FormData(e.currentTarget).get("choice")
        if (!answer) return
        answers.push(checkPractice(findTask(id), answer))
        drawPractice()
        $("prompt").focus()
      })
      return
    }
    const last = question === practice.length - 1
    const total = answers.filter(item => item.correct).length
    $("exercise").innerHTML = `
      <h2 id="prompt" tabindex="-1">${action(result.keep)} task ${format(id)}</h2>
      <p class="choice-result ${result.correct ? "keep" : "out"}">${result.correct ? "Correct" : "You chose “" + action(!result.keep) + "”"}</p>
      <p>${feedback[id]}</p>
      ${last ? `<p class="score">${total} of 3 decisions matched the rule.</p>` : ""}
      <button class="action" id="continue" type="button">${last ? "Start again" : "Next task →"}</button>`
    $("continue").addEventListener("click", () => {
      if (last) {
        question = 0
        answers = []
      } else question++
      drawPractice()
      $("practice-rows").setAttribute("tabindex", "-1")
      $("practice-rows").focus({preventScroll: true})
      window.scrollTo(0, 0)
    })
  }

  setup()
})()
