// SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
//
// SPDX-License-Identifier: AGPL-3.0-or-later

// Used by tools/style_check.py: reports every function with its name, its first and its last line. The rules that come
// with ESLint report only the head of a function, and not the name that it is assigned to.

function nameOf(node, source) {
  const { parent } = node;
  if (node.id) return node.id.name;
  if (parent.value === node && parent.key) return source.getText(parent.key);
  if (parent.type === "VariableDeclarator") return source.getText(parent.id);
  if (parent.type !== "AssignmentExpression") return "";
  return source.getText(parent.left);
}

// With the names of the functions and classes around it: “send” in one function excuses no “send” elsewhere.
function pathOf(node, source) {
  const own = nameOf(node, source);
  if (!own) return "";
  const names = [own];
  for (let up = node.parent; up; up = up.parent) {
    if (/Function|^Class(Declaration|Expression)$/.test(up.type)) names.unshift(nameOf(up, source));
  }
  return names.filter(Boolean).join(".");
}

// “(function () { … })()” around a whole file: the only statement of it
function isWrapper(node) {
  const call = node.parent;
  return call.type === "CallExpression" && call.callee === node && call.parent.type === "ExpressionStatement"
    && call.parent.parent.type === "Program" && call.parent.parent.body.length === 1;
}

const functions = {
  create(context) {
    return {
      ":function"(node) {
        if (isWrapper(node)) return;
        const { parent } = node;
        const whole = parent.value === node && parent.key ? parent : node;
        context.report({ loc: whole.loc, message: "{{name}}", data: { name: pathOf(node, context.sourceCode) } });
      },
    };
  },
};

export default [{
  linterOptions: { noInlineConfig: true, reportUnusedDisableDirectives: "off" },
  plugins: { fooodie: { rules: { functions } } },
  rules: { "fooodie/functions": "error" },
}];
