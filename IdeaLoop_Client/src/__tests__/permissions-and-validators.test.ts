import { describe, expect, it } from "vitest";

import { hasPermission, hasRole, PERMISSIONS } from "@/lib/permissions";
import { ideaFormSchema } from "@/lib/validators/idea.schema";
import { implementationFormSchema } from "@/lib/validators/implementation.schema";
import { decisionFormSchema } from "@/lib/validators/review.schema";

describe("RBAC permissions and roles", () => {
  it("enforces strict hierarchy across USER, ADMIN, and SUPERADMIN", () => {
    expect(hasPermission("USER", PERMISSIONS.IDEAS_CREATE)).toBe(true);
    expect(hasPermission("USER", PERMISSIONS.IDEAS_APPROVE)).toBe(false);
    expect(hasPermission("USER", PERMISSIONS.USERS_MANAGE)).toBe(false);

    expect(hasPermission("ADMIN", PERMISSIONS.IDEAS_APPROVE)).toBe(true);
    expect(hasPermission("ADMIN", PERMISSIONS.REVIEWS_MANAGE)).toBe(true);
    expect(hasPermission("ADMIN", PERMISSIONS.ADMIN_CONFIGURE)).toBe(false);

    expect(hasPermission("SUPERADMIN", PERMISSIONS.ADMIN_CONFIGURE)).toBe(true);
    expect(hasPermission("SUPERADMIN", PERMISSIONS.USERS_MANAGE)).toBe(true);

    expect(hasRole("ADMIN", ["ADMIN", "SUPERADMIN"])).toBe(true);
    expect(hasRole("USER", ["ADMIN", "SUPERADMIN"])).toBe(false);
  });
});

describe("Zod validation schemas", () => {
  it("validates idea submission fields and lengths", () => {
    const invalid = ideaFormSchema.safeParse({
      title: "Hi",
      department: "QA",
      description: "Too short",
      expected_impact: "Short",
    });
    expect(invalid.success).toBe(false);

    const valid = ideaFormSchema.safeParse({
      title: "Automated QA Environment Booking Bot",
      department: "QA & Release Engineering",
      description:
        "Build a Teams/Slack bot to book shared QA environments and prevent test data collisions.",
      expected_impact: "Save 5 engineering hours per sprint across product teams.",
    });
    expect(valid.success).toBe(true);
  });

  it("requires a reason when rejecting or requesting revision", () => {
    const missingReason = decisionFormSchema.safeParse({
      new_status: "REJECTED",
      reason: "",
    });
    expect(missingReason.success).toBe(false);

    const withReason = decisionFormSchema.safeParse({
      new_status: "REJECTED",
      reason: "Out of software innovation portfolio scope.",
    });
    expect(withReason.success).toBe(true);
  });

  it("prevents target completion date before start date", () => {
    const invalidDates = implementationFormSchema.safeParse({
      idea_id: "11111111-1111-1111-1111-111111111111",
      owner_id: "22222222-2222-2222-2222-222222222222",
      title: "PII Masking Pipeline Rollout",
      description: "Implement masking pipeline for QA and staging databases.",
      start_date: "2027-03-10",
      target_completion_date: "2027-02-01",
    });
    expect(invalidDates.success).toBe(false);
  });
});
