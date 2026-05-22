import logging
import os
import csv
import json
import asyncio
import aiohttp
import random
from tqdm import tqdm
from datetime import datetime

logger = logging.getLogger('spider.search_spider')

class SearchSpider:
    def __init__(self, config):
        self.keyword_list = config.get('keyword_list', [])
        self.search_pages = config.get('search_pages', 10)
        self.cookie = config.get('cookie', '')
        self.random_wait_seconds = config.get('random_wait_seconds', [6, 10])
        self.output_dir = config.get('output_dir', os.path.join(os.getcwd(), 'weibo', 'search_results'))
        
        # Determine base output dir
        from absl import flags
        FLAGS = flags.FLAGS
        if FLAGS.is_parsed() and FLAGS.output_dir is not None:
            self.output_dir = os.path.join(FLAGS.output_dir, 'search_results')
            
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def _clean_text(self, text):
        """Simple HTML tag removal and cleanup"""
        if not text:
            return ""
        import re
        text = re.sub(r'<br\s*/?>', '\n', text)
        text = re.sub(r'<[^>]+>', '', text)
        text = text.replace('&quot;', '"').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        text = text.strip()
        return text

    async def fetch_page(self, session, keyword, page):
        url = 'https://m.weibo.cn/api/container/getIndex'
        params = {
            'containerid': f'100103type=1&q={keyword}',
            'page_type': 'searchall',
            'page': page
        }
        headers = {
            'Cookie': self.cookie,
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1',
            'Referer': 'https://m.weibo.cn/'
        }
        
        for _ in range(3):
            try:
                async with session.get(url, params=params, headers=headers, timeout=15) as response:
                    if response.status == 200:
                        return await response.json()
            except Exception as e:
                logger.warning(f"Request failed: {e}")
            await asyncio.sleep(2)
        return None

    def extract_data(self, data, keyword):
        results = []
        if not data or 'data' not in data or 'cards' not in data['data']:
            return results
            
        for card in data['data']['cards']:
            mblog = None
            if "mblog" in card:
                mblog = card["mblog"]
            elif card.get("card_type") == 11 and "card_group" in card:
                for c in card["card_group"]:
                    if "mblog" in c:
                        mblog = c["mblog"]
                        break
            
            if mblog:
                weibo_url = f"https://weibo.com/{mblog.get('user', {}).get('id')}/{mblog.get('bid')}"
                result = {
                    '关键词': keyword,
                    '发布者': mblog.get('user', {}).get('screen_name', '未知'),
                    '正文内容': self._clean_text(mblog.get('text', '')),
                    '发布时间': mblog.get('created_at', ''),
                    '点赞数': mblog.get('attitudes_count', 0),
                    '评论数': mblog.get('comments_count', 0),
                    '转发数': mblog.get('reposts_count', 0),
                    '微博URL': weibo_url
                }
                
                # Format created_at to YYYY-MM-DD HH:MM
                # Weibo format: "Mon Apr 27 06:56:49 +0800 2026"
                try:
                    dt = datetime.strptime(result['发布时间'], '%a %b %d %H:%M:%S %z %Y')
                    result['发布时间'] = dt.strftime('%Y-%m-%d %H:%M')
                except Exception:
                    pass # Keep original format if parsing fails
                    
                results.append(result)
        return results

    def write_csv(self, keyword, data):
        if not data:
            return
            
        file_path = os.path.join(self.output_dir, f"{keyword}.csv")
        headers = ['关键词', '发布者', '正文内容', '发布时间', '点赞数', '评论数', '转发数', '微博URL']
        
        file_exists = os.path.exists(file_path)
        with open(file_path, 'a', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            if not file_exists:
                writer.writeheader()
            writer.writerows(data)
            
    async def start(self):
        if not self.keyword_list:
            logger.info("没有配置 keyword_list，跳过关键字搜索。")
            return
            
        logger.info(f"开始关键字搜索任务，关键字列表: {self.keyword_list}")
        
        async with aiohttp.ClientSession() as session:
            for keyword in self.keyword_list:
                logger.info(f"开始抓取关键字: {keyword}")
                total_crawled = 0
                
                for page in tqdm(range(1, self.search_pages + 1), desc=f'Search "{keyword}"'):
                    data = await self.fetch_page(session, keyword, page)
                    if data:
                        # Weibo API often returns ok=0 when no more results
                        if data.get('ok') != 1 and not data.get('data', {}).get('cards'):
                            logger.info(f"关键字 {keyword} 没有更多数据，结束。")
                            break
                            
                        extracted = self.extract_data(data, keyword)
                        if extracted:
                            self.write_csv(keyword, extracted)
                            total_crawled += len(extracted)
                        else:
                            # Might be empty cards page
                            pass
                    else:
                        logger.warning(f"获取关键字 {keyword} 第 {page} 页失败。")
                        
                    # Sleep to prevent blocking
                    await asyncio.sleep(random.randint(*self.random_wait_seconds))
                
                logger.info(f"关键字 {keyword} 抓取完毕，共获取 {total_crawled} 条微博。")
                logger.info('-' * 50)
