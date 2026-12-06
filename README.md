# llm_chat

### **Airline Baggage, Transit, Flight Delay & Refund Policy Assistant**

* **The Real-World Problem:** Travelers constantly run into stressful, time-sensitive questions at the airport or while booking: 
- *"Does my economy ticket include a carry-on plus a personal item?"*,
- *"What is the maximum standard bag size?"*, 
- *"Are skis or a bicycle subject to extra requirements?"*, 
- *"Do I need a visa or separate ticket when transiting?"*, 
- *"My flight was delayed by 4 hours—do I get a free hotel or cash compensation?"*, or 
- *"Can I get a refund if I cancel within 24 hours?"* 

Airline websites bury these answers across dozens of fine-print fare tables, baggage calculators, transit pages, and passenger-rights documents.
* **The Solution:** A local RAG chatbot loaded with open-source airline conditions of carriage, baggage allowance tables, fare rules, transit guidance, and government aviation passenger rights (such as EU261, US DOT rules, or CAAS guidelines). Users ask plain-English questions about a specific airline or situation, and the bot retrieves the exact policy rule and cites the source document.

---

### Why This Fits Your Requirements

* **High Volume & Diverse Data:** Every major airline publishes multi-page PDFs for baggage fees, special and non-standard baggage, dangerous goods rules, transit requirements, refund policies, and fare classes—plus government aviation authorities publish extensive passenger compensation handbooks.
* **100% Open-Source Data:** Airline tariffs, conditions of carriage, and statutory passenger protection guidelines are publicly posted online for free download or scraping.
* **Runs Smoothly on a Standard PC:** Because fare rules, baggage limits, and transit requirements involve structured tables alongside policy text, pairing a lightweight local embedding model like **`nomic-embed-text-v1.5`** (0.3 GB VRAM, 8K context) with **Qdrant** or **ChromaDB** and an 8B local model via **Ollama** keeps memory usage low and responses fast.

---

### Airline Coverage

The initial knowledge base will cover the following approximate top 25 airlines by annual passenger volume. Airline rankings can change by year and source, and some organizations report airline groups rather than individual carriers. Refresh this list from an authoritative traffic source before a production data release.

1. American Airlines
2. Delta Air Lines
3. Ryanair
4. United Airlines
5. Southwest Airlines
6. China Southern Airlines
7. China Eastern Airlines
8. IndiGo
9. Air China
10. easyJet
11. Wizz Air
12. Lufthansa
13. International Airlines Group (IAG)
14. Turkish Airlines
15. Air France-KLM
16. Emirates
17. Qatar Airways
18. All Nippon Airways (ANA)
19. Japan Airlines
20. Singapore Airlines
21. Korean Air
22. Hainan Airlines
23. LATAM Airlines
24. Alaska Airlines
25. JetBlue

For airline groups, coverage should include the group-level rules and the operating airline on the user's ticket. British Airways and Iberia should be collected under IAG; Air France and KLM should be collected under Air France-KLM.

---

### Supported Policy Areas

* **Standard baggage:** Carry-on and personal-item dimensions, weight limits, cabin allowances, checked-bag limits, size calculations, route-specific variations, and fare-class differences.
* **Non-standard baggage:** Oversize, overweight, excess, sporting equipment, musical instruments, mobility devices, strollers, pets, firearms, bicycles, skis, surfboards, and other special baggage.
* **Transit and connecting flights:** Minimum connection times, self-transfer versus protected transfer, interline baggage handling, rechecking rules, terminal changes, transit arrangements, and airport or transit-visa information.
* **Fare rules:** Included baggage by ticket and fare class, paid and unpaid baggage, change and cancellation terms, 24-hour cancellation rules, and no-show policies.
* **Flight disruptions:** Delay, cancellation, missed connection, denied boarding, rerouting, meal and hotel obligations, and available cash or refund compensation.
* **Passenger rights:** Regional and national protections, including EU261, US DOT rules, UK261, CAAS requirements, and other applicable regulations.

The assistant must distinguish information that comes from airline policy, airport or government guidance, fare rules, or generic travel information. It should warn the user when a rule depends on ticket type, route, date, fare family, loyalty status, or the operating and marketing carriers.

---

### Plain Breakdown of How to Build It

1. **Collect & Parse the Documents:**
* Download public PDFs and web pages for the 25 listed airlines covering **Baggage Allowances**, **Special and Non-Standard Baggage**, **Transit**, **Conditions of Carriage**, **Refund/Change Policies**, and **Passenger Rights** guides.
* Use a layout-aware parser (like **Docling** or **PyMuPDF**) so weight/dimension tables (e.g., `23 kg / 158 cm`) and dense transit instructions stay intact instead of turning into jumbled text.

2. **Chunk & Tag with Metadata:**
* Split documents by policy section and attach clear metadata tags to every chunk: `airline_name`, `operating_airline`, `policy_category` (for example `standard_baggage`, `special_baggage`, `transit`, `delays`, or `refunds`), `fare_class`, `route`, `effective_date`, and `page_number`.
* Metadata filtering ensures that a question about **Singapore Airlines** does not accidentally retrieve baggage limits or transit rules for **AirAsia**.

3. **Embed & Store Locally:**
* Generate embeddings locally using **`nomic-embed-text-v1.5`** or **`Qwen3-Embedding-0.6B`** via Ollama, and store the vectors on disk in **ChromaDB** or **LanceDB**.

4. **Retrieve & Answer with Citations:**
* Extract the airline, route, fare class, baggage type, and policy category from the user's question before filtering the vector search.
* Pull the top 3–5 matching policy chunks and pass them to a local LLM (**Llama 3.1 8B** or **Qwen 2.5 7B**).
* Instruct the model to state exact dimensions, weight limits, fees, transit conditions, and dates, cite the specific policy document and page, and clearly label uncertainty or missing route-specific details.

---

### Official Source Links

Links in this section are first-party starting points for collecting the knowledge base. Airline pages can be regional, fare-dependent, or updated without notice. Verify the effective date and route-specific rules before ingestion. The following list is based on public sources checked on 2026-12-02.

Some sources points to 
Liquid rules => https://www.tsa.gov/travel/security-screening/liquids-aerosols-gels-rule

#### American Airlines
* [Baggage policy](https://www.aa.com/i18n/travel-info/baggage/baggage.jsp)
* [Oversize and overweight baggage](https://www.aa.com/pubcontent/en_US/travel-info/baggage/oversize-and-overweight-baggage.html)
* [Specialty and sports baggage](https://www.aa.com/web/i18n/travel-info/baggage/specialty-and-sports.html)
* [International travel information](https://www.aa.com/i18n/travel-information/international-travel/international-travel.jsp)
* [Conditions of carriage](https://www.aa.com/i18n/customer-service/support/conditions-of-carriage.jsp)

#### Delta Air Lines
* **Baggage overview:** [Baggage & Travel Fees](https://www.delta.com/us/en/baggage/overview), [Carry-On Baggage](https://www.delta.com/us/en/baggage/carry-on-baggage)
* **Checked baggage:** [Baggage Overview](https://www.delta.com/us/en/baggage/checked-baggage/overview), [Excess, Overweight & Oversized Baggage](https://www.delta.com/us/en/baggage/checked-baggage/excess-overweight-baggage), [Embargoes & Destination Restrictions](https://www.delta.com/us/en/baggage/checked-baggage/embargoes-restrictions), [General Baggage Conditions & Rules](https://www.delta.com/content/www/en_US/traveling-with-us/baggage/before-your-trip/general-conditions-and-rules.html)
* **Baggage allowances:** [Military](https://www.delta.com/us/en/baggage/checked-baggage/military-baggage-allowance), [Medallion & Credit Card](https://www.delta.com/us/en/baggage/checked-baggage/medallion-baggage-allowance), [First Bag Free for Eligible Card Members](https://www.delta.com/us/en/baggage/checked-baggage/first-checked-bag-free)
* **Special baggage:** [Overview](https://www.delta.com/us/en/baggage/special-items/overview), [Children & Infant Items](https://www.delta.com/us/en/baggage/special-items/children-infant-items), [Fragile, Bulky & Other Items](https://www.delta.com/us/en/baggage/special-items/fragile-bulky-other-items), [Medical Supplies & Wheelchairs](https://www.delta.com/us/en/baggage/special-items/medical-supplies-wheelchairs), [Musical Instruments](https://www.delta.com/us/en/baggage/special-items/musical-instruments), [Sporting Equipment](https://www.delta.com/us/en/baggage/special-items/sporting-equipment)
* **Restricted items:** [Overview](https://www.delta.com/us/en/baggage/prohibited-or-restricted-items/overview), [Ammunition, Explosives & Firearms](https://www.delta.com/us/en/baggage/prohibited-or-restricted-items/ammunition-explosives-firearms), [Battery- or Fuel-Powered Items](https://www.delta.com/us/en/baggage/prohibited-or-restricted-items/battery-or-fuel-powered), [Personal Care & Medical Items](https://www.delta.com/us/en/baggage/prohibited-or-restricted-items/personal-care-medical-items)
* **Pets and animals:** [Pet Travel](https://www.delta.com/us/en/pet-travel/overview), [International Pet Travel](https://www.delta.com/us/en/pet-travel/international-connection-pet-travel), [Shipping Your Pet](https://www.delta.com/us/en/pet-travel/shipping-your-pet), [Trained Service Animals](https://www.delta.com/us/en/accessible-travel-services/service-animals)
* **Special travelers:** [Children & Infant Travel](https://www.delta.com/us/en/children-infant-travel/overview), [Accessible Travel Services](https://www.delta.com/us/en/accessible-travel-services/overview), [Medical and Mobility Devices](https://www.delta.com/us/en/accessible-travel-services/assistive-devices-medication), [Special Circumstances](https://www.delta.com/us/en/special-circumstances/overview)
* **Travel requirements:** [Travel Planning Center](https://www.delta.com/us/en/travel-planning-center/travel-planning-overview), [Travel Requirements Guide](https://www.delta.com/us/en/travel-planning-center/know-before-you-go/travel-requirements-guide), [Destination Explorer](https://www.delta.com/us/en/travel-planning-center/find-your-destination/explore-top-destinations), [Check-In Overview](https://www.delta.com/us/en/check-in-security/overview)
* **Flight issues:** [Delayed or Canceled Flights](https://www.delta.com/us/en/change-cancel/delayed-or-canceled-flight), [Schedule Changes](https://www.delta.com/us/en/change-cancel/schedule-changes), [Cancellations & Refunds](https://www.delta.com/us/en/change-cancel/cancel-flight), [Tarmac Delay Contingency Plan](https://www.delta.com/us/en/legal/plan-for-tarmac-delays)
* **Baggage problems:** [Damaged, Delayed or Lost Baggage](https://www.delta.com/us/en/baggage/delayed-lost-damaged-baggage), [Track Checked Baggage](https://www.delta.com/us/en/baggage/checked-baggage/track-checked-baggage), [Lost Personal Items](https://app.nettracer.aero/lf-pax/delta/landing)
* **Partner and fare rules:** [Flight Partners’ Baggage Policies](https://www.delta.com/us/en/baggage/additional-baggage-information/flight-partners), [Change or Cancel a Ticket](https://www.delta.com/us/en/change-cancel/overview), [Customer Service Plan](https://www.delta.com/us/en/legal/customer-commitment), [U.S. Contract of Carriage](https://www.delta.com/us/en/legal/contract-of-carriage-dgr), [International Contract of Carriage](https://www.delta.com/us/en/legal/contract-of-carriage-igr)

#### Ryanair
* [Bag policies](https://help.ryanair.com/hc/en-gb/sections/12489178346129-Bag-Policies)
* [Terms and conditions](https://help.ryanair.com/hc/en-gb/categories/12503197676561-Terms-and-Conditions)
* Ryanair generally does not offer protected airline connections; verify transfer eligibility and separate-ticket risk through the customer help centre.

#### Southwest Airlines
* [International travel information](https://www.southwest.com/international-travel/)

#### United Airlines
Use the official United [travel help and baggage hub](https://www.united.com/en/us/fly/help.html). Navigate to Baggage, Special Items, Travel Documents, and Contract of Carriage. The pages are region and ticket dependent.

#### China Southern Airlines
Use the official [China Southern baggage and travel services](https://www.csair.com/en/) hub. Search within the site for Baggage Service, Special Baggage, Transit, and Conditions of Carriage.

#### China Eastern Airlines
Use the official [China Eastern global travel guide](https://www.ceair.com/global/en/). Navigate to luggage, special baggage, transit, and carriage conditions.

#### IndiGo
Use the official [IndiGo help centre](https://www.goindigo.in/). Navigate to Baggage, Special Baggage, Travel Information, and Terms & Conditions.

#### Air China
Use the official [Air China services portal](https://www.airchina.com.cn/en/index.shtml). Navigate to baggage services, special baggage, transfer, and conditions of carriage.

#### easyJet
* [Cabin baggage](https://www.easyjet.com/en/help/baggage/cabin-bags)

#### Wizz Air
The Wizz Air site blocks automated requests. Start at the official [information and services](https://wizzair.com/en-gb/information-and-services) page and navigate to Baggage and Conditions of Carriage.

#### Lufthansa
The Lufthansa site blocks automated requests. Start at the official [United States baggage overview](https://www.lufthansa.com/us/en/baggage-overview) and follow links for special baggage and contract conditions.

#### International Airlines Group (IAG)
* [IAG airline portfolio](https://www.iag.com/about-us/airlines)
* [British Airways baggage](https://www.britishairways.com/content/information/baggage-essentials)
* [British Airways special baggage](https://www.britishairways.com/content/information/baggage-essentials/special-baggage)
* [British Airways conditions of carriage](https://www.britishairways.com/content/information/legal-notice/conditions-of-carriage)
* [Iberia baggage](https://www.iberia.com/us/baggage/)
* [Iberia special baggage](https://www.iberia.com/us/baggage/special-baggage/)

#### Turkish Airlines
Use the official [Turkish Airlines](https://www.turkishairlines.com/) site. Navigate to baggage, extra baggage, special baggage, flight connections, and conditions of carriage.

#### Air France-KLM
Use the official [Air France](https://wwws.airfrance.us/) and [KLM](https://www.klm.com/) travel sites. Navigate to baggage, special baggage, connecting flights, travel documents, ticket conditions, and conditions of carriage.

#### Emirates
Use the official [Emirates](https://www.emirates.com/) site. Navigate to baggage allowances, special baggage, visa and travel requirements, and conditions of carriage.

#### Qatar Airways
Use the official [Qatar Airways](https://www.qatarairways.com/) site. Navigate to baggage allowance, special baggage, travel requirements, and terms of carriage.

#### All Nippon Airways (ANA)
Use the official [ANA international](https://www.ana.co.jp/en/us/) travel site. Navigate to baggage information, special baggage, travel connections, and terms and conditions.

#### Japan Airlines
Use the official [Japan Airlines international](https://www.jal.co.jp/jp/en/) site. Navigate to baggage, special baggage, transfer and connection guidance, and conditions.

#### LATAM Airlines
Use the official [LATAM](https://www.latamairlines.com/us/en) travel site. Navigate to baggage, special baggage, connecting flights, and conditions of carriage.

#### Singapore Airlines
* [Baggage information](https://www.singaporeair.com/en_UK/us/travel-info/baggage/)
* [Conditions of carriage](https://www.singaporeair.com/en_UK/us/legal-notices/conditions-of-carriage/)

#### Korean Air
The Korean Air site blocks automated requests. Start at the official [plan your travel](https://www.koreanair.com/contents/plan-your-travel) page and follow links for baggage, transit, and terms.

#### Hainan Airlines
* [Baggage information](https://www.hainanairlines.com/US/US/Baggage)
* [Special baggage](https://www.hainanairlines.com/US/US/Baggage/SpecialBaggage)
* [Travel and transit guidance](https://www.hainanairlines.com/US/US/TravelGuide)
* [Conditions of carriage](https://www.hainanairlines.com/US/US/Conditions)

#### Alaska Airlines
* [Baggage](https://www.alaskaair.com/content/travel-info/baggage)

#### JetBlue
* [Baggage](https://www.jetblue.com/help/baggage)
* [Sports and special items](https://www.jetblue.com/help/sports-and-special-items)
* [International travel and documents](https://www.jetblue.com/help/international-travel)
* [Contract of carriage](https://www.jetblue.com/legal/contract-of-carriage)


Future works:
- Voice Activated 
- Translation for 10 languages