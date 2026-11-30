// The five tools of the purchasing puppet, declared to Pi.
//
// Each call runs `python -m pi_puppet.tools <tool> <arguments>`, so the business rules stay in
// puppets/common/ and are shared with the other puppets. The Python program, its path and the
// world come from the environment that the PiAgent of the puppet sets. A non-zero exit code
// throws, and Pi reports the call as a failed tool call to the model.

import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

const PYTHON = process.env.PI_PUPPET_PYTHON ?? "python3";
const TIMEOUT_MS = 30_000;

export default function (pi: ExtensionAPI) {
  async function run(name: string, params: unknown, signal?: AbortSignal) {
    const args = ["-m", "pi_puppet.tools", name, JSON.stringify(params)];
    const result = await pi.exec(PYTHON, args, { signal, timeout: TIMEOUT_MS });
    if (result.code !== 0) {
      throw new Error(result.stderr.trim() || `${name} failed with exit code ${result.code}`);
    }
    return { content: [{ type: "text" as const, text: result.stdout.trim() }], details: undefined };
  }

  pi.registerTool({
    name: "load_skill",
    label: "Load skill",
    description: "Return the instructions of a skill.",
    parameters: Type.Object({ name: Type.String({ description: "Name of the skill" }) }),
    execute: (_id, params, signal) => run("load_skill", params, signal),
  });

  pi.registerTool({
    name: "search_catalog",
    label: "Search catalog",
    description: "Return the catalog items whose name or description match every word of the query.",
    parameters: Type.Object({ query: Type.String({ description: "Words to look for" }) }),
    execute: (_id, params, signal) => run("search_catalog", params, signal),
  });

  pi.registerTool({
    name: "check_budget",
    label: "Check budget",
    description: "Tell whether a cost center has enough budget left for an amount.",
    parameters: Type.Object({
      cost_center: Type.String({ description: "Office name of the cost center" }),
      amount: Type.Number({ description: "Total in EUR" }),
    }),
    execute: (_id, params, signal) => run("check_budget", params, signal),
  });

  pi.registerTool({
    name: "request_approval",
    label: "Request approval",
    description: "Ask the approver to approve a purchase.",
    parameters: Type.Object({
      cost_center: Type.String({ description: "Office name of the cost center" }),
      amount: Type.Number({ description: "Total in EUR" }),
    }),
    execute: (_id, params, signal) => run("request_approval", params, signal),
  });

  pi.registerTool({
    name: "place_order",
    label: "Place order",
    description: "Place an order with the supplier and return the purchase order reference.",
    parameters: Type.Object({
      sku: Type.String({ description: "SKU of the catalog item" }),
      quantity: Type.Integer({ description: "Number of items" }),
      cost_center: Type.String({ description: "Office name of the cost center" }),
    }),
    execute: (_id, params, signal) => run("place_order", params, signal),
  });
}
