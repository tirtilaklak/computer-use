"use strict"

// Matrix order is row-major, with scores on rows and counting units on columns.
const Review = (() => {
  const spotlight = [64, 90, 89, 84, 169]
  const practice = [131, 214, 123]
  const format = id => String(id).padStart(3, "0")

  function counts(task) {
    const values = []
    for (const scores of [task.beside, task.published]) {
      const full = [...task.records].filter((record, i) => scores[i] === "F")
      values.push(full.length, new Set(full).size)
    }
    return values
  }

  function compare(tasks, minimum, start) {
    if (!Number.isInteger(minimum) || minimum < 1 || minimum > 9 || ![0,1,2].includes(start)) {
      throw new RangeError("Invalid comparison")
    }
    const output = {totals: [0, 0, 0, 0], enter: [], leave: [], both: 0, neither: 0}
    for (const task of tasks) {
      const values = counts(task)
      values.forEach((n, i) => { if (n >= minimum) output.totals[i]++ })
      const row = {id: task.id, before: values[start], after: values[3]}
      if (row.before >= minimum && row.after >= minimum) output.both++
      else if (row.before < minimum && row.after < minimum) output.neither++
      else if (row.after >= minimum) output.enter.push(row)
      else output.leave.push(row)
    }
    return output
  }

  function lookup(input, tasks) {
    const raw = input.trim()
    if (!/^\d{1,3}$/.test(raw)) return null
    return tasks.find(t => t.id === Number(raw)) || null
  }

  function checkPractice(task, answer) {
    if (!practice.includes(task.id) || !["keep", "leave"].includes(answer)) {
      throw new RangeError("Choose a practice task and a decision")
    }
    const keep = counts(task)[3] >= 2
    return {keep, correct: keep === (answer === "keep"), answer}
  }

  return {spotlight, practice, format, counts, compare, lookup, checkPractice}
})()

if (typeof module !== "undefined") module.exports = Review
