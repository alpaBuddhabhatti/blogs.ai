If(
    Local.Status = "PENDING", "WAIT",
    !Local.HasReviewer, "CHECK_RECORD",
    Local.Status = "APPROVED", "PAYMENT_REVIEW",
    Local.Status = "REJECTED", "DECLINED",
    "CHECK_RECORD"
)
