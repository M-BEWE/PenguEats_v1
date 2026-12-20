# PenguEats – Project Brief

## Product summary
PenguEats is a desktop restaurant-management system for Pingu, a penguin who operates a fish restaurant in an Antarctic setting. It centralizes restaurant operations in one application.

## Problem
The restaurant needs a reliable way to monitor fish stock and freshness, process customer orders, understand operating performance, recommend feasible dishes, and retain customer preference information.

## Project vision
Develop an integrated, beginner-understandable Python application that helps a small restaurant reduce avoidable stock waste, process orders consistently, monitor financial performance and improve customer service.

## Intended users
- Primary user: Pingu, the restaurant owner/operator.
- Secondary users: restaurant staff who may enter stock, customers and orders.
- Project stakeholder: a prospective business partner/investor evaluating the product's operational value.

## Objectives
1. Maintain accurate fish inventory and freshness information.
2. Record customers and process orders.
3. Update stock and financial records consistently after sales.
4. Track revenue, cost of goods sold, operating expenses and profit.
5. Suggest recipes based on usable ingredients.
6. Learn customer preferences from completed order history using transparent rules.
7. Present the product and its development process in a 15-minute IU oral project report.

## Scope
Included: desktop interface, local SQLite database, core restaurant workflows, basic reports, sample/demo data, validation and automated tests.

Not included in the initial version: online ordering, payment gateway integration, cloud synchronization, multi-branch deployment, real AI/ML, supplier marketplace or production-grade security.

## Success definition
The application should reliably demonstrate all five task capabilities. Core records should persist after restarting the application. Invalid or insufficient-stock orders should be rejected safely. Financial calculations should be explainable and tested. The final report should demonstrate the real application and honestly reflect its limitations.

## Assumptions to validate
- The initial product is a single-computer desktop application.
- Currency and tax treatment will be selected and documented before financial implementation.
- Freshness rules and near-expiry thresholds will be configurable or explicitly documented.
- A recipe is available only when all required ingredients are in usable stock.
