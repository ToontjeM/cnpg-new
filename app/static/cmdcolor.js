/* Color for the commands in the step cards: three levels of attention, by the first words of each line.
   ctl  a command that changes the cluster or the data (apply, patch, delete, scale, cnpg promote ...): bold, the line to read first
   chk  a command that shows the consequence (get, describe, cnpg status, logs, wait, a SELECT ...): the way to check and learn
   plb  plumbing (echo, sleep, loops, variable assignments, comments): grey
   body the lines of a heredoc (a manifest or SQL): neutral, YAML keys and comments tinted
   A heuristic, not a parser: it reads one line at a time and a line that continues with a backslash keeps the class of its first line.
   Pure: text in, text out. Every line is escaped before a span is added, so the result is safe to put in innerHTML. */
const CMD_CTL = /^(kubectl\s+(apply|create|patch|delete|scale|replace|annotate|label|set|rollout\s+restart|cordon|drain|taint|expose|run)\b|kubectl\s+cnpg\s+(promote|restart|fencing|hibernate|backup|destroy|reload|maintenance|certificate|install|publication|subscription)\b|helm\s+(upgrade|install|uninstall)\b)/;
const CMD_SQL_WRITE = /\b(insert|update|delete|create|drop|alter|truncate|grant|revoke)\b/i;
const CMD_CHK = /^(kubectl\s+(get|describe|wait|logs|top|explain|api-resources|api-versions|version|auth|cluster-info|events|rollout\s+status|exec|cnpg\s+(status|psql|logs|report|version|plugin))\b|helm\s+(status|list|get|show)\b|curl|psql|docker|kind\s+get|grep|cat|head|tail|jq|openssl|diff|find|du|ls)\b/;
const CMD_PLB = /^(#|echo\b|sleep\b|until\b|while\b|for\b|do\b|done\b|if\b|then\b|else\b|elif\b|fi\b|case\b|esac\b|export\b|set\b|true\b|false\b|printf\b|read\b|test\b|\[|\}|\{|cd\b|:|unset\b|local\b|return\b|exit\b|[A-Za-z_][A-Za-z0-9_]*(\(\))?\s*(=|\{)|[A-Za-z_][A-Za-z0-9_]*\(\))/;

function classifyCmd(text) {
  const out = []; let heredoc = null, prev = null, cont = false;
  for (const raw of String(text).split("\n")) {
    const line = raw.trim();
    let cls;
    // `X=$(kubectl ...)` is the command inside it; `kubectl -n ns ...` is `kubectl ...` for the verb tests
    const head = line.replace(/^[A-Za-z_][A-Za-z0-9_]*=\$\(/, "").replace(/^kubectl\s+(-n|--namespace)\s+\S+\s+/, "kubectl ");
    if (heredoc) { cls = "body"; if (line === heredoc) { cls = prev; heredoc = null; } }
    else if (cont) cls = prev;
    else if (!line) cls = "plb";
    else if (head !== line && CMD_CTL.test(head)) cls = "ctl";
    else if (head !== line && CMD_CHK.test(head)) cls = "chk";
    else if (CMD_PLB.test(line)) cls = "plb";
    else if (CMD_CTL.test(head)) cls = "ctl";
    else if (/^kubectl\s+cnpg\s+psql\b/.test(head) && CMD_SQL_WRITE.test(head)) cls = "ctl";
    else if (CMD_CHK.test(head)) cls = "chk";
    else cls = "oth";
    if (!heredoc && !cont) { prev = cls; const m = line.match(/<<-?\s*['"]?([A-Za-z_]+)['"]?/); if (m && !line.startsWith("#")) heredoc = m[1]; }
    cont = !heredoc && /\\\s*$/.test(raw);
    out.push({ text: raw, cls });
  }
  return out;
}

/* YAML keys and comments inside a heredoc body, and nothing else: the body is already shown plainly */
function tintBody(escaped) {
  const m = escaped.match(/^(\s*-?\s*)([\w./-]+)(:)(.*)$/);
  const body = m ? `${m[1]}<span class="ck">${m[2]}</span>${m[3]}${m[4]}` : escaped;
  return body.replace(/(\s#.*)$/, '<span class="cc">$1</span>').replace(/^(\s*#.*)$/, '<span class="cc">$1</span>');
}

function highlightCmd(text) {
  const esc2 = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  return classifyCmd(text).map(({ text: t, cls }) => `<span class="cl cl-${cls}">${cls === "body" ? tintBody(esc2(t)) : esc2(t)}</span>`).join("\n");
}
