<img src="./signal.png" width="100%" alt="b0ndk — Data Science and Frontend">

I build storefronts with **React and Next.js**. The part I like exploring with **Python** is what happens after a redesign. Did checkout get easier, or did the audience change?

### Data science

In this **simulated checkout experiment**, A leads overall. B leads on both desktop and mobile.

<img src="./conversion.png" width="100%" alt="Checkout conversion for A vs B. Overall 21% vs 14%, desktop 25% vs 30%, mobile 5% vs 10%.">

Desktop visitors converted more often. They made up **80% of A’s traffic** and only **20% of B’s**. With an even split of desktop and mobile traffic for both designs, B leads **20% to 15%**.

<details>
<summary><strong>Reproduce the comparison in Python</strong></summary>

This reversal is called **Simpson’s paradox**. Each pair below gives the number of completed orders and checkout visits in the simulated data.

```python
visits = {
    "A": {"desktop": (200, 800), "mobile": (10, 200)},
    "B": {"desktop": (60, 200), "mobile": (80, 800)},
}

for design, devices in visits.items():
    orders, sessions = zip(*devices.values())
    observed = sum(orders) / sum(sessions)
    rates = [paid / total for paid, total in devices.values()]
    equal_mix = sum(rates) / len(rates)
    print(f"{design}   observed {observed:.0%}   equal mix {equal_mix:.0%}")
```

</details>

### Frontend

<p align="center">
  <a href="https://github.com/b0ndk/Tiba-Book-Store"><img src="./tiba.png" width="49%" alt="Tiba Book Store — Arabic bookstore built with Next.js and Firebase"></a>
  <a href="https://github.com/b0ndk/eternity"><img src="./eternity.png" width="49%" alt="Eternity — React and Vite storefront with a wishlist and checkout"></a>
</p>

<p align="right"><a href="https://github.com/b0ndk?tab=repositories">All repositories →</a></p>
