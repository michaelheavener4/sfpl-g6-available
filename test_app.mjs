import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import vm from "node:vm";

function loadHelpers() {
  const sandbox = { window: {}, globalThis: null, Intl };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(new URL("./ddc.js", import.meta.url), "utf8"), sandbox);
  vm.runInContext(fs.readFileSync(new URL("./app.js", import.meta.url), "utf8"), sandbox);
  return sandbox.G6_HELPERS;
}

const helpers = loadHelpers();

test("parseYear extracts 4-digit years from copyright and range formats", () => {
  assert.equal(helpers.parseYear("2025"), 2025);
  assert.equal(helpers.parseYear("c2011"), 2011);
  assert.equal(helpers.parseYear("c2000-"), 2000);
  assert.equal(helpers.parseYear("[2018]"), 2018);
  assert.equal(helpers.parseYear(""), 0);
  assert.equal(helpers.parseYear("n.d."), 0);
});

test("collectionOf classifies Mystery and Sci-Fi & Fantasy alongside existing collections", () => {
  assert.equal(helpers.collectionOf("M ABRAMS M"), "Mystery");
  assert.equal(helpers.collectionOf("SF ABERCROM"), "Sci-Fi & Fantasy");
  assert.equal(helpers.collectionOf("F AUSTEN"), "Fiction");
  assert.equal(helpers.collectionOf("006.3 Y907i"), "Nonfiction");
  assert.equal(helpers.collectionOf("TEEN SF PULL"), "Teen");
  assert.equal(helpers.collectionOf("J567.9 DINO"), "Juvenile");
  assert.equal(helpers.collectionOf("GN WATCH"), "Graphic novels");
  assert.equal(helpers.collectionOf("FRENCH F CAMUS"), "Other");
  assert.equal(helpers.collectionClass("Sci-Fi & Fantasy"), "pill-sci-fi-fantasy");
  assert.equal(helpers.collectionClass("Mystery"), "pill-mystery");
});

test("ddcCodeOf parses prefixed and plain DDC call numbers", () => {
  assert.equal(helpers.ddcCodeOf("006.3 Y907i"), "006");
  assert.equal(helpers.ddcCodeOf("J567.9 DINO"), "567");
  assert.equal(helpers.ddcCodeOf("SPANISH 641.5 COOK"), "641");
  assert.equal(helpers.ddcCodeOf("F AUSTEN"), "");
});

test("ddcGroupRowHTML clarifies counts when a section spans pages", () => {
  const book = { ddcCode: "006", ddc: { code: "006", sectionLabel: "Special computer methods" } };
  const full = helpers.ddcGroupRowHTML(book, 5, 5, false);
  assert.match(full, />5 titles</);

  const partial = helpers.ddcGroupRowHTML(book, 3, 12, false);
  assert.match(partial, />3 of 12 titles on this page</);
});

test("csvCell neutralizes spreadsheet formula prefixes and quotes special characters", () => {
  assert.equal(helpers.csvCell("=CMD()"), "'=CMD()");
  assert.equal(helpers.csvCell("+123"), "'+123");
  assert.equal(helpers.csvCell("-foo"), "'-foo");
  assert.equal(helpers.csvCell("@SUM(A1)"), "'@SUM(A1)");
  assert.equal(helpers.csvCell('Title, "Quoted"'), '"Title, ""Quoted"""');
  assert.equal(helpers.csvCell("Normal Title"), "Normal Title");
});
