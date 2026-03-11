"""
salesforce/dummy_data.py
Fake Salesforce records that mirror real Salesforce REST API response shapes.
No logic here — just data.
"""

ACCOUNTS = [
    {
        "Id": "001xx000003GYn1AAG",
        "Name": "Pfizer Chemicals Ltd",
        "Type": "Vendor",
        "Industry": "Pharmaceuticals",
        "AnnualRevenue": 51000000,
        "BillingCity": "New York",
        "BillingCountry": "USA",
        "Phone": "+1-212-555-0101",
        "Website": "www.pfizer-chem.com",
        "Status__c": "Active",
    },
    {
        "Id": "001xx000003GYn2AAG",
        "Name": "BioSupply Europe GmbH",
        "Type": "Vendor",
        "Industry": "Biotechnology",
        "AnnualRevenue": 28000000,
        "BillingCity": "Munich",
        "BillingCountry": "Germany",
        "Phone": "+49-89-555-0202",
        "Website": "www.biosupply.eu",
        "Status__c": "Active",
    },
    {
        "Id": "001xx000003GYn3AAG",
        "Name": "MedPack India Pvt Ltd",
        "Type": "Vendor",
        "Industry": "Pharmaceuticals",
        "AnnualRevenue": 12000000,
        "BillingCity": "Mumbai",
        "BillingCountry": "India",
        "Phone": "+91-22-555-0303",
        "Website": "www.medpack.in",
        "Status__c": "Active",
    },
]

OPPORTUNITIES = [
    {
        "Id": "006xx000003GYo1AAG",
        "Name": "API-Grade Raw Materials Q2",
        "AccountId": "001xx000003GYn1AAG",
        "AccountName": "Pfizer Chemicals Ltd",
        "Amount": 45000.00,
        "StageName": "Prospecting",
        "CloseDate": "2026-04-15",
        "Currency": "USD",
        "Probability": 60,
    },
    {
        "Id": "006xx000003GYo2AAG",
        "Name": "Chromatography Columns Deal",
        "AccountId": "001xx000003GYn2AAG",
        "AccountName": "BioSupply Europe GmbH",
        "Amount": 28500.00,
        "StageName": "Negotiation",
        "CloseDate": "2026-03-30",
        "Currency": "EUR",
        "Probability": 80,
    },
    {
        "Id": "006xx000003GYo3AAG",
        "Name": "Packaging Materials Q2",
        "AccountId": "001xx000003GYn3AAG",
        "AccountName": "MedPack India Pvt Ltd",
        "Amount": 12750.00,
        "StageName": "Closed Won",
        "CloseDate": "2026-05-01",
        "Currency": "USD",
        "Probability": 100,
    },
]

CONTACTS = [
    {
        "Id": "003xx000003GYp1AAG",
        "FirstName": "Sarah",
        "LastName": "Johnson",
        "AccountId": "001xx000003GYn1AAG",
        "AccountName": "Pfizer Chemicals Ltd",
        "Title": "Accounts Payable Manager",
        "Email": "ap@pfizer-chem.com",
        "Phone": "+1-212-555-0101",
    },
    {
        "Id": "003xx000003GYp2AAG",
        "FirstName": "Hans",
        "LastName": "Mueller",
        "AccountId": "001xx000003GYn2AAG",
        "AccountName": "BioSupply Europe GmbH",
        "Title": "Sales Director",
        "Email": "invoices@biosupply.eu",
        "Phone": "+49-89-555-0202",
    },
]

LEADS = [
    {
        "Id": "00Qxx000003GYq1AAG",
        "FirstName": "Raj",
        "LastName": "Patel",
        "Company": "CryoTech Supplies Corp",
        "Title": "VP Sales",
        "Email": "raj.patel@cryotech.com",
        "Phone": "+1-312-555-0505",
        "Status": "New",
        "LeadSource": "Trade Show",
    },
    {
        "Id": "00Qxx000003GYq2AAG",
        "FirstName": "Emily",
        "LastName": "Chen",
        "Company": "LabEquip Solutions Inc",
        "Title": "Procurement Head",
        "Email": "emily.chen@labequip.com",
        "Phone": "+1-617-555-0404",
        "Status": "Working",
        "LeadSource": "Web",
    },
]