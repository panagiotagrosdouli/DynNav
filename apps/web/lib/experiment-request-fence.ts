// A request may resolve even after abort; identity is the final publication gate.
export function createExperimentRequestFence() {
  let current: AbortController | null = null;
  function invalidate() {
    const previous = current;
    current = null;
    previous?.abort();
  }
  function begin() {
    invalidate();
    current = new AbortController();
    return current;
  }
  function isCurrent(request: AbortController) {
    return current === request && !request.signal.aborted;
  }
  return { begin, invalidate, isCurrent };
}
