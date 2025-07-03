import streamlit as st
import pandas as pd
import io

# 初始化資料暫存區與欄位狀態
if "all_data" not in st.session_state:
    st.session_state.all_data = []

for key in ["場所名稱", "品牌名稱", "器材名稱", "最小重量", "最大重量", "每片重量差"]:
    if key not in st.session_state:
        st.session_state[key] = ""
if "品牌區段_鎖定" not in st.session_state:
    st.session_state["品牌區段_鎖定"] = False
if "場所名稱_鎖定" not in st.session_state:
    st.session_state["場所名稱_鎖定"] = False
if "current_measurements" not in st.session_state:
    st.session_state.current_measurements = []

# 側邊欄：清單+刪除+下載格式選擇
with st.sidebar:
    st.title("已完成機器清單")
    if st.session_state.all_data:
        for idx, record in enumerate(st.session_state.all_data):
            col1, col2 = st.columns([8, 1])
            with col1:
                st.write(f"{idx+1}. {record['場所名稱']} - {record['品牌名稱']} - {record['器材名稱']}")
            with col2:
                if st.button("🗑️", key=f"delete_{idx}"):
                    st.session_state.all_data.pop(idx)
                    st.experimental_rerun()
    else:
        st.info("尚未完成任何機器紀錄")

    if st.session_state.all_data:
        long_records = []
        for record in st.session_state.all_data:
            for measurement in record["量測資料"]:
                long_records.append({
                    "場所名稱": record["場所名稱"],
                    "品牌名稱": record["品牌名稱"],
                    "器材名稱": record["器材名稱"],
                    "最小重量": float(record["最小重量"]),
                    "最大重量": float(record["最大重量"]),
                    "每片重量差": float(record["每片重量差"]),
                    "重量設定": float(measurement["重量設定"]),
                    "角度": float(measurement["角度"]),
                    "拉力": float(measurement["拉力"]),
                    "標註": measurement.get("標註", "")
                })

        df = pd.DataFrame(long_records)

        format_option = st.selectbox("選擇下載格式", ["CSV格式", "Excel格式（含分頁與圖表）"])

        if format_option == "CSV格式":
            csv = df.to_csv(index=False).encode("utf-8-sig")
            st.download_button("下載資料（CSV格式）", data=csv, file_name="健身器材量測資料.csv", mime="text/csv")

        if format_option == "Excel格式（含分頁與圖表）":
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                df.to_excel(writer, index=False, sheet_name='總資料')
                workbook = writer.book

                機器列表 = df[["品牌名稱", "器材名稱"]].drop_duplicates().reset_index(drop=True)
                顏色清單 = ['red', 'blue', 'green', 'orange', 'purple']

                for idx, row in 機器列表.iterrows():
                    品牌名稱 = row['品牌名稱']
                    器材名稱 = row['器材名稱']
                    df_器材 = df[(df['品牌名稱'] == 品牌名稱) & (df['器材名稱'] == 器材名稱)].reset_index()

                    sheet_name = f"{品牌名稱[:10]}_{器材名稱[:15]} ({idx+1})"
                    df_器材.to_excel(writer, index=False, sheet_name=sheet_name)
                    worksheet = writer.sheets[sheet_name]

                    col_角度 = df_器材.columns.get_loc("角度")
                    col_拉力 = df_器材.columns.get_loc("拉力")

                    row_offset = 2

                    for c_idx, 重量 in enumerate(df_器材['重量設定'].unique()):

                        子表 = df_器材[df_器材['重量設定'] == 重量]

                        if 子表.empty:
                            continue

                        chart = workbook.add_chart({'type': 'line'})
                        顏色 = 顏色清單[c_idx % len(顏色清單)]

                        起始列 = 子表.index.min() + 1
                        結束列 = 子表.index.max() + 1

                        chart.add_series({
                            'name': f'重量 {重量}kg',
                            'categories': [sheet_name, 起始列, col_角度, 結束列, col_角度],
                            'values': [sheet_name, 起始列, col_拉力, 結束列, col_拉力],
                            'line': {'color': 顏色, 'width': 2.25},
                            'marker': {'type': 'circle', 'size': 6, 'border': {'color': 'black'}, 'fill': {'color': 顏色}}
                        })

                        y_min = 子表['拉力'].min()
                        y_max = 子表['拉力'].max()
                        y_range = y_max - y_min
                        buffer = y_range * 0.1 if y_range != 0 else 1
                        chart.set_y_axis({'min': y_min - buffer, 'max': y_max + buffer})

                        worksheet.insert_chart(f'J{row_offset}', chart)
                        row_offset += 15

            excel_data = output.getvalue()
            st.download_button("下載資料（Excel格式）", data=excel_data, file_name="健身器材量測資料.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# 主畫面：資料輸入
st.title("健身器材力線記錄工具")

st.subheader("場所名稱設定")
if not st.session_state["場所名稱_鎖定"]:
    temp_場所 = st.text_input("請輸入場所名稱", value=st.session_state["場所名稱"])
    if st.button("確認場所名稱"):
        if temp_場所:
            st.session_state["場所名稱"] = temp_場所
            st.session_state["場所名稱_鎖定"] = True
        else:
            st.warning("場所名稱不得為空")
else:
    st.success(f"目前場所名稱：{st.session_state['場所名稱']}")
    if st.button("修改場所名稱"):
        st.session_state["場所名稱_鎖定"] = False

if st.session_state["場所名稱_鎖定"]:
    st.subheader("品牌與規格設定區段")

    if not st.session_state["品牌區段_鎖定"]:
        品牌名稱 = st.text_input("品牌名稱", value=st.session_state["品牌名稱"])
        器材名稱 = st.text_input("器材名稱", value=st.session_state["器材名稱"])
        最小重量 = st.number_input("最小重量 (kg)", min_value=0.0, key="最小重量_input")
        最大重量 = st.number_input("最大重量 (kg)", min_value=0.0, key="最大重量_input")
        每片重量差 = st.number_input("每片重量差 (kg)", min_value=0.0, key="每片重量差_input")

        if st.button("確認以上區段設定"):
            if all([品牌名稱, 器材名稱]):
                st.session_state["品牌名稱"] = 品牌名稱
                st.session_state["器材名稱"] = 器材名稱
                st.session_state["最小重量"] = 最小重量
                st.session_state["最大重量"] = 最大重量
                st.session_state["每片重量差"] = 每片重量差
                st.session_state["品牌區段_鎖定"] = True
            else:
                st.warning("品牌名稱與器材名稱不得為空")
    else:
        st.success(f"品牌：{st.session_state['品牌名稱']} | 器材名稱：{st.session_state['器材名稱']} | 最小重量：{st.session_state['最小重量']} | 最大重量：{st.session_state['最大重量']} | 每片重量差：{st.session_state['每片重量差']}")
        if st.button("修改以上區段"):
            st.session_state["品牌區段_鎖定"] = False

if st.session_state["場所名稱_鎖定"] and st.session_state["品牌區段_鎖定"]:
    st.subheader("重量設定與量測資料")

    with st.form("量測表單"):
        col1, col2, col3, col4 = st.columns([1, 1, 1, 2])  # 前三欄均等，標註加寬

        with col1:
            重量設定 = st.number_input("重量 (kg)", min_value=0.0, key="重量設定_input")
        with col2:
            角度 = st.number_input("角度 (度)", min_value=0.0, key="角度_input")
        with col3:
            拉力 = st.number_input("拉力 (kg)", min_value=0.0, key="拉力_input")
        with col4:
            標註 = st.text_input("標註", key="標註_input")

        submitted = st.form_submit_button("新增本次角度與拉力資料")
        if submitted:
            st.session_state.current_measurements.append({
                "重量設定": 重量設定,
                "角度": 角度,
                "拉力": 拉力,
                "標註": 標註
            })
            st.success("已新增一筆角度與拉力資料")

    placeholder = st.empty()
    if st.session_state.current_measurements:
        with placeholder.container():
            st.write("本次機器量測資料（重量、角度、拉力、標註）：")
            df_temp = pd.DataFrame(st.session_state.current_measurements)
            edited_df = st.data_editor(df_temp, num_rows="dynamic", key="資料表_key")
            st.session_state.current_measurements = edited_df.to_dict("records")

    if st.button("儲存並結束該台機器量測"):
        if not st.session_state.current_measurements:
            st.warning("請至少新增一筆角度與拉力資料")
        else:
            st.session_state.all_data.append({
                "場所名稱": st.session_state["場所名稱"],
                "品牌名稱": st.session_state["品牌名稱"],
                "器材名稱": st.session_state["器材名稱"],
                "最小重量": st.session_state["最小重量"],
                "最大重量": st.session_state["最大重量"],
                "每片重量差": st.session_state["每片重量差"],
                "量測資料": st.session_state.current_measurements.copy()
            })
            st.success("本台機器資料已儲存，請繼續下一台")
            st.session_state.current_measurements = []
            st.session_state["品牌名稱"] = ""
            st.session_state["器材名稱"] = ""
            st.session_state["最小重量"] = ""
            st.session_state["最大重量"] = ""
            st.session_state["每片重量差"] = ""
            st.session_state["品牌區段_鎖定"] = False
