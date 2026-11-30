import sys; sys.dont_write_bytecode = True  # 第一個敘述:之後 import 的產品碼與輔助模組都不會寫出 .pyc
{{產品碼與測試輔助模組的 import,一行一個,全部排在第一行之後;沒有就刪掉這一行}}


def before_scenario(context, scenario):
    {{每個情境開始前要備好的東西,例如啟動受測的子行程、建立暫存目錄,存進 context}}


def after_scenario(context, scenario):
    {{每個情境結束後要收掉的東西,例如結束子行程、刪掉暫存目錄}}
