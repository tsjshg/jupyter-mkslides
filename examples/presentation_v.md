# サンプルプレゼンテーション

jupyter-mkslides の動作確認


Note:

これは発表者用のメモです。スライドには表示されません。


---


## 通常のセル

slide_type 未設定のセルは 1 セル 1 ページになります。


---



```python
print('Hello, mkslides!')
```

    Hello, mkslides!


これは fragment セル。前のスライドに続けて表示されます。


-v-


### サブスライド

`-v-` で縦方向に区切られます。


---



```python
plot()  # グラフを描画
```




    
![png](presentation_v_files/presentation_v_6_0.png)
    




---



```python
df  # polars の DataFrame を表示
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


## まとめ

- ここが最後のスライドです
