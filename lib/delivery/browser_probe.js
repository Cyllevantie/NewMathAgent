/* Runner-owned probe injected into a temporary copy of the candidate page. */
((plan, markerId) => {
    "use strict";
    const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    let finished = false;
    let marker;
    const record = (reason, observations = {}) => {
        if (finished) return;
        finished = true;
        marker = document.createElement("pre");
        marker.hidden = true;
        marker.id = markerId;
        marker.textContent = JSON.stringify({reason, ...observations});
        (document.body || document.documentElement).append(marker);
    };

    window.addEventListener("error", (event) => {
        if (event instanceof ErrorEvent) record("page_error", {detail: event.message});
    });
    window.addEventListener("unhandledrejection", (event) => {
        record("page_error", {detail: String(event.reason)});
    });

    const find = (selector) => {
        const matches = document.querySelectorAll(selector);
        if (matches.length > 1) throw new Error("selector matched more than one element");
        return matches[0];
    };
    const visible = (element) => {
        if (!element || !element.getClientRects().length) return false;
        const style = getComputedStyle(element);
        if (style.visibility !== "visible") return false;
        for (let parent = element; parent; parent = parent.parentElement) {
            if (getComputedStyle(parent).opacity === "0") return false;
        }
        return true;
    };
    const readOutput = () => {
        const element = find(plan.output);
        if (!visible(element)) return null;
        const value = element instanceof HTMLInputElement ? element.value : element.innerText;
        return value.trim() || null;
    };
    const operate = (control) => {
        if (!visible(control) || control.matches(":disabled") || control.readOnly) {
            throw new Error("control is hidden, disabled or read-only");
        }
        if (plan.event === "click") {
            if (!control.matches("button,[role=button],input[type=button],input[type=checkbox],input[type=radio]")) {
                throw new Error("click requires a button, checkbox or radio control");
            }
            control.click();
            return;
        }
        if (!control.matches("select,textarea,input:not([type=checkbox],[type=radio],[type=button],[type=file],[type=hidden])")) {
            throw new Error("input/change requires a native value control");
        }
        const previous = control.value;
        control.value = plan.value;
        if (control.value !== plan.value || control.value === previous) {
            throw new Error("control rejected the declared value or did not change");
        }
        control.dispatchEvent(new Event(plan.event, {bubbles: true, composed: true}));
    };

    window.addEventListener("load", async () => {
        try {
            const readyDeadline = Date.now() + 1800;
            let control;
            let before;
            do {
                if (finished) return;
                control = find(plan.control);
                before = readOutput();
                if (visible(control) && !control.matches(":disabled") && before !== null) break;
                await delay(25);
            } while (Date.now() < readyDeadline);
            if (!visible(control) || before === null) {
                record("initial_output_unavailable");
                return;
            }
            const control_before = control.matches("input[type=checkbox],input[type=radio]")
                ? control.checked : control.value ?? null;
            operate(control);
            const control_after = control.matches("input[type=checkbox],input[type=radio]")
                ? control.checked : control.value ?? null;

            const deadline = Date.now() + 2200;
            let after = before;
            let changedAt = Date.now();
            do {
                if (finished) return;
                const current = readOutput();
                if (current !== after) {
                    after = current;
                    changedAt = Date.now();
                }
                if (after !== null && after !== before && Date.now() - changedAt >= 125) {
                    record("completed", {before, after, control_before, control_after});
                    return;
                }
                await delay(25);
            } while (Date.now() < deadline);
            record("output_not_updated", {before, after, control_before, control_after});
        } catch (error) {
            record("interaction_error", {detail: error.message});
        }
    }, {once: true});
})
