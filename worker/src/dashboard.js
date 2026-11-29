import { dashboardHTML as baseDashboardHTML } from "./desktop.js";
import { enhanceDashboardHTML } from "./copyguard-ui.js";

export function dashboardHTML(username = "flashhez777") {
  return enhanceDashboardHTML(baseDashboardHTML(username));
}
