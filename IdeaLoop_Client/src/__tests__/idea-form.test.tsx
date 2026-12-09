import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { IdeaForm } from "@/components/ideas/idea-form";

describe("IdeaForm validation and double-submit protection", () => {
  it("shows validation errors when submitted with empty fields", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(<IdeaForm mode="create" isSubmitting={false} onSubmit={onSubmit} />);

    await user.click(screen.getByRole("button", { name: /submit idea/i }));

    await waitFor(() => {
      expect(screen.getByText(/title must be at least 5 characters/i)).toBeInTheDocument();
      expect(screen.getByText(/description must be at least 30 characters/i)).toBeInTheDocument();
    });
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("submits valid form values and disables submit button when isSubmitting is true", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    const { rerender } = render(
      <IdeaForm mode="create" isSubmitting={false} onSubmit={onSubmit} />
    );

    await user.type(screen.getByLabelText(/idea title/i), "Automated PII Masking Pipeline");
    await user.type(
      screen.getByLabelText(/detailed description/i),
      "Build an automated PII masking pipeline whenever production snapshots are cloned into QA."
    );
    await user.type(
      screen.getByLabelText(/expected business impact/i),
      "Ensure GDPR compliance and eliminate manual database sanitization."
    );

    await user.click(screen.getByRole("button", { name: /submit idea/i }));

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledTimes(1);
    });

    rerender(<IdeaForm mode="create" isSubmitting={true} onSubmit={onSubmit} />);
    expect(screen.getByRole("button", { name: /submit idea/i })).toBeDisabled();
  });
});
