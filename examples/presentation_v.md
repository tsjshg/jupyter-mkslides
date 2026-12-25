# Sample presentation

A quick check of jupyter-mkslides


Note:

This is a speaker note. It is not shown on the slide.


---


## Regular cell

Each cell without a slide_type becomes its own slide.


---



```python
print('Hello, mkslides!')
```

    Hello, mkslides!


This is a fragment cell. It is appended to the previous slide.


-v-


### Subslide

A subslide cell starts a new slide too. mkslides can stack it vertically instead.


---



```python
plot()  # draw a chart
```




    
![png](presentation_v_files/presentation_v_6_0.png)
    




---



```python
df  # show a polars DataFrame
```




<small>
<div><style>
.dataframe > thead > tr,
.dataframe > tbody > tr {
  text-align: right;
  white-space: pre-wrap;
}
</style>
shape: (2, 1)<table border="1" class="dataframe"><thead><tr><th>date_col</th></tr><tr><td>datetime[ns]</td></tr></thead><tbody><tr><td>2026-09-10 09:00:00</td></tr><tr><td>2026-09-11 09:00:00</td></tr></tbody></table></div>
</small>




---


## Summary

- This is the last slide
