"use strict"

const test = require("node:test")
const assert = require("node:assert/strict")
const path = require("node:path")
const fs = require("node:fs")
const read = name => fs.readFileSync(path.join(__dirname, name), "utf8")
const html = read("Start.html")
const data = JSON.parse(html.match(/<script type="application\/json" id="catalog">([^<]+)<\/script>/)[1])
const {compare, counts, format, lookup, checkPractice, practice, spotlight} = require("./logic.js")
const {tasks} = data
const get = id => lookup(String(id), tasks)

// Independent tabulations by complete episode fingerprint, computed from the CSV.
// Each entry gives the four cell totals and the three pairs of entry and exit counts.
const oracle = [
  [[145, 145, 154, 154], [9, 0], [9, 0], [0, 0]],
  [[116, 107, 121, 114], [5, 7], [7, 0], [0, 7]],
  [[96, 87, 102, 91], [4, 9], [5, 1], [0, 11]],
  [[70, 58, 76, 66], [6, 10], [8, 0], [0, 10]],
  [[45, 39, 53, 45], [6, 6], [6, 0], [0, 8]],
  [[36, 30, 39, 32], [2, 6], [2, 0], [0, 7]],
  [[22, 17, 24, 21], [2, 3], [4, 0], [0, 3]],
  [[9, 6, 13, 7], [1, 3], [1, 0], [0, 6]],
  [[2, 1, 3, 1], [0, 1], [0, 0], [0, 2]],
]

test("the standalone file includes the tested sources and catalog", () => {
  assert.ok(html.includes(read("logic.js")))
  assert.ok(html.includes(read("app.js")))
  assert.deepEqual(tasks, JSON.parse(read("tasks.json")))
  assert.equal(data.models.length, 9)
  assert.equal(tasks.length, 300)
  assert.equal(tasks.reduce((n, task) => n + new Set(task.records).size, 0), 2489)
  assert.equal(tasks.filter(task => new Set(task.records).size === 8).length, 211)
})

test("all nine thresholds and all three starting lists", () => {
  oracle.forEach(([totals, ...deltas], i) => {
    const minimum = i + 1
    deltas.forEach((delta, start) => {
      const r = compare(tasks, minimum, start)
      assert.deepEqual(r.totals, totals)
      assert.deepEqual([r.enter.length, r.leave.length], delta)
      assert.equal(r.both + r.enter.length, r.totals[3])
      assert.equal(r.both + r.leave.length, r.totals[start])
      assert.equal(r.both + r.neither + r.enter.length + r.leave.length, 300)
      for (const row of r.enter) assert.ok(row.before < minimum && row.after >= minimum)
      for (const row of r.leave) assert.ok(row.before >= minimum && row.after < minimum)
    })
  })
  assert.throws(() => compare(tasks, 0, 1), RangeError)
  assert.throws(() => compare(tasks, 10, 1), RangeError)
  assert.throws(() => compare(tasks, 1, 3), RangeError)
})

test("the two teaching comparisons identify the precise changes", () => {
  const one = compare(tasks, 1, 1)
  const two = compare(tasks, 2, 0)
  assert.deepEqual(one.enter.map(row => row.id), [41, 64, 65, 68, 77, 94, 95, 169, 214])
  assert.deepEqual(one.enter.map(row => row.after), [3, 7, 1, 1, 7, 1, 1, 4, 2])
  assert.equal(one.leave.length, 0)
  assert.deepEqual(two.enter.map(row => row.id), [41, 64, 77, 169, 214])
  assert.deepEqual(two.leave.map(row => row.id), [90, 131, 152, 228, 235, 240, 257])
  assert.ok(two.leave.every(row => row.before === 2 && row.after === 1))
  assert.deepEqual([two.both, two.neither], [109, 179])
})

test("all five featured tasks use correct source lines and full-credit counts", () => {
  assert.deepEqual(spotlight, [64, 90, 89, 84, 169])
  assert.deepEqual(spotlight.map(id => get(id).line), [44, 67, 66, 61, 134])
  assert.deepEqual(spotlight.map(id => counts(get(id))), [
    [0,0,8,7], [2,1,2,1], [2,1,3,2], [4,3,3,2], [0,0,5,4]
  ])
  assert.equal(get(64).beside, "ZPPPPPPPP")
  assert.equal(get(84).published, "ZZZZZFFFZ")
  assert.equal(get(89).published, "ZZZFZZFFZ")
  assert.equal(get(90).records, "ABCDEFGGH")
})

test("task ID lookup accepts padded IDs but skips gaps and nonnumeric input", () => {
  for (const task of tasks) {
    assert.equal(get(format(task.id)), task)
    assert.equal(get(task.id), task)
  }
  assert.equal(get(" 064 "), get(64))
  for (const invalid of ["", "005", "64e0", "0640", "0x40", "-1", "421", "6.4", "<b>"]) {
    assert.equal(get(invalid), null)
  }
})

test("the three practice decisions always use the two-record rule", () => {
  assert.deepEqual(practice, [131, 214, 123])
  assert.ok(practice.every(id => !spotlight.includes(id)))
  const correct = ["leave", "keep", "keep"]
  practice.forEach((id, i) => {
    for (const answer of ["leave", "keep"]) {
      const result = checkPractice(get(id), answer)
      assert.equal(result.correct, answer === correct[i])
      assert.equal(result.keep, correct[i] === "keep")
    }
  })
  assert.throws(() => checkPractice(get(131), ""), RangeError)
  assert.throws(() => checkPractice(get(64), "keep"), RangeError)
  assert.deepEqual(practice.map(id => counts(get(id))), [[2,1,2,1], [0,0,2,2], [2,1,3,2]])
})
