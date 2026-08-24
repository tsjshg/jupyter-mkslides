# サンプルプレゼンテーション

nbconvert-mkslides の動作確認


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


## まとめ

- ここが最後のスライドです
