"""Predefined documents shared by the tool-calling and structured-output tabs."""

SAMPLE_DOCUMENTS = {
    "Diffusion LLMs (short article excerpt)": """\
Diffusion language models generate text differently from autoregressive models. Instead of \
producing one token at a time from left to right, a diffusion model starts from a fully masked \
or noisy sequence and refines the whole sequence over a handful of denoising steps. Each step can \
resolve tokens in any order, not strictly left to right, and multiple tokens can become confident \
in the same step. This means diffusion models can, in principle, generate a full response in far \
fewer sequential steps than an autoregressive model needs tokens, which is why they are often \
described as faster at inference time. The tradeoff is that training diffusion language models is \
less mature than training autoregressive ones, and the ecosystem of tooling, benchmarks, and \
production deployments is still catching up. Mercury, built by Inception Labs, is one of the first \
commercially available diffusion language models and exposes both a standard streaming mode and a \
diffusion visualization mode that lets developers watch the denoising process happen step by step.""",
    "Sample service contract (fictional)": """\
This Service Agreement is entered into between Acme Consulting LLC ("Provider") and Northwind \
Retail Inc. ("Client"). Provider agrees to deliver a customer analytics dashboard within twelve \
weeks of the effective date. Client agrees to pay a fixed fee of forty-eight thousand dollars, \
payable in three installments of sixteen thousand dollars each, due at project kickoff, at the \
midpoint milestone, and upon final delivery. Provider will assign no fewer than two engineers to \
the project at all times. Either party may terminate this agreement with thirty days written \
notice. In the event of termination, Client shall pay for all work completed up to the termination \
date on a pro-rated basis. This agreement is governed by the laws of the State of Delaware.""",
}
