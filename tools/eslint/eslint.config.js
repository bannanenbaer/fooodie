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
  return source.getText(parent.left.property || parent.left);
}

const functions = {
  create(context) {
    return {
      ":function"(node) {
        const { parent } = node;
        // “(function () { … })()” around a whole file is none
        if (parent.type === "CallExpression" && parent.callee === node) return;
        const whole = parent.value === node && parent.key ? parent : node;
        context.report({ loc: whole.loc, message: "{{name}}", data: { name: nameOf(node, context.sourceCode) } });
      },
    };
  },
};

export default [{
  linterOptions: { noInlineConfig: true, reportUnusedDisableDirectives: "off" },
  plugins: { fooodie: { rules: { functions } } },
  rules: { "fooodie/functions": "error" },
}];
