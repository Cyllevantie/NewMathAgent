import { DEFAULT_CONTESTS } from "../data/constants";
import { LATEX_PACKAGE_OPTIONS } from "../data/latexPackages";
import type { ConfirmMode } from "../types/studio";

export const validTeamNumber = (value: string) => /^[A-Za-z0-9_-]{0,32}$/.test(value.trim());
export const teamNumberHint = "队号限 32 位以内的英文字母、数字、下划线和短横线";
export const packageDefaultsKey = "nma:new-session:default-latex-packages";

export function validPackages(value: unknown): value is string[] {
  return Array.isArray(value) && new Set(value).size === value.length &&
    value.every((id) => {
      const option = LATEX_PACKAGE_OPTIONS.find((pkg) => pkg.id === id);
      return option && (option.requires || []).every((dependency) => value.includes(dependency));
    });
}

export function readPackageDefaults(): string[] {
  try {
    const ids: unknown = JSON.parse(localStorage.getItem(packageDefaultsKey) || "[]");
    return validPackages(ids) ? ids : [];
  } catch {
    return [];
  }
}

// null means "use the current settings". Only accept known overrides from this tab.
export const draftValidators = {
  contest: (value: unknown): value is string | null =>
    value === null || DEFAULT_CONTESTS.some(({ id }) => id === value),
  output: (value: unknown): value is string | null =>
    value === null || typeof value === "string",
  confirmMode: (value: unknown): value is ConfirmMode | null =>
    value === null || value === "auto" || value === "manual",
};
