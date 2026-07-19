from services.analysis_service.app.analysis_core import (
    analyze_csv_dataset,
    recommend_visualizations,
)


SAMPLE_CSV = """date,channel,city,visits,orders,revenue
2026-01-01,weibo,beijing,120,12,3999.5
2026-01-02,weibo,shanghai,180,19,5999.0
2026-01-03,search,beijing,90,8,2200.0
2026-01-04,search,shenzhen,210,25,8100.0
"""


WEIBO_CSV = """platform_post_id,content,create_time,liked_count,comment_count,share_count,ip_location,author_gender,comment_content,comment_like_count
5009735120324552,国家不是明令禁止进口福岛的产品吗，农夫山泉这是通过怎么样的途径进口我国的,2024/03/08 19:29:52,2888,147,105,广东,m,要不就是违规进口，要不就是虚假宣传,356
5009735120324552,国家不是明令禁止进口福岛的产品吗，农夫山泉这是通过怎么样的途径进口我国的,2024/03/08 19:29:52,2888,147,105,河北,m,倭寇杂钟，妖孽！,278
5009735120324552,国家不是明令禁止进口福岛的产品吗，农夫山泉这是通过怎么样的途径进口我国的,2024/03/08 19:29:52,2888,147,105,上海,m,所以，一丁点都没有冤枉它家,73
5011000000000001,农夫山泉回应争议，相关信息仍需进一步核验,2024/03/10 08:20:00,1600,80,51,广东,f,支持公开说明，也希望更多证据,30
"""


def test_analyze_csv_dataset_returns_profile_and_methods():
    result = analyze_csv_dataset(SAMPLE_CSV)

    assert result["shape"] == {"rows": 4, "columns": 6}
    assert "visits" in result["numeric_summary"]
    assert result["numeric_summary"]["orders"]["mean"] == 16.0
    assert result["column_types"]["date"] == "datetime"
    assert "correlation" in result
    assert "revenue" in result["correlation"]
    assert any(item["name"] == "描述性统计" for item in result["analysis_methods"])


def test_visualization_recommender_covers_common_chart_families():
    profile = analyze_csv_dataset(SAMPLE_CSV)
    charts = recommend_visualizations(profile)
    chart_names = {item["chart"] for item in charts}

    assert "折线图" in chart_names
    assert "分组柱状图" in chart_names
    assert "散点图" in chart_names
    assert "相关性热力图" in chart_names


def test_weibo_dataset_gets_social_media_method_recommendations():
    result = analyze_csv_dataset(WEIBO_CSV)
    method_names = {item["method"] for item in result["smart_recommendations"]}
    chart_names = {item["chart"] for item in result["visualization_recommendations"]}

    assert result["dataset_domain"] == "social_media"
    assert "文本内容分析" in method_names
    assert "时序趋势分析" in method_names
    assert "多指标关联分析" in method_names
    assert "地域分布分析" in method_names
    assert "词频排行图" in chart_names
    assert "地域分布图" in chart_names
