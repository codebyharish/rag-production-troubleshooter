# Fault #10: the next payments release, with a realistic coding mistake in it.
ARG BASE=shoplite/payments:0.1.0
FROM ${BASE}
USER root
# "payment.amount" does not exist, so every payment raises an unhandled error.
RUN sed -i 's/(payment.order_id, payment.amount_cents),/(payment.order_id, payment.amount),/' app.py \
    && grep -q 'payment.amount),' app.py
USER 10001
