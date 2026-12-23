/*
 * The line between the page and its stage. A skin runs in a frame of its own, so that it can
 * neither read nor stop the page around it: both only send each other messages.
 */

// One end of the line. `answers` are what the other end can ask for by name, and `told` hears
// what the other end says without a question.
export function line(port, answers, told = () => {}) {
  const waiting = new Map();
  let last = 0;
  port.onmessage = async ({ data }) => {
    // The other end can be a skin that speaks for the stage.
    if (data === null || typeof data !== "object") return;
    if ("answer" in data) {
      if (!waiting.has(data.answer)) return;
      const { resolve, reject } = waiting.get(data.answer);
      waiting.delete(data.answer);
      if (data.error === undefined) resolve(data.value);
      else reject(new Error(data.error));
    } else if (data.id === undefined) told(data.name, data.value);
    else {
      try {
        port.postMessage({ answer: data.id, value: await answers[data.name](data.value) });
      } catch (error) {
        port.postMessage({ answer: data.id, error: String(error?.message ?? error) });
      }
    }
  };
  return {
    ask(name, value) {
      last += 1;
      const id = last;
      return new Promise((resolve, reject) => {
        waiting.set(id, { resolve, reject });
        port.postMessage({ id, name, value });
      });
    },
    tell: (name, value) => port.postMessage({ name, value }),
  };
}
