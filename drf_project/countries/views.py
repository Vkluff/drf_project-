import os
import random
from datetime import datetime
from io import BytesIO

import requests
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, NotFound
from django.http import HttpResponse
from PIL import Image, ImageDraw, ImageFont
from django.http import FileResponse

from .models import Country, Status
from .serializers import CountrySerializer, StatusSerializer

# External API endpoints
COUNTRIES_API_URL = os.environ.get('COUNTRIES_API_URL', "https://restcountries.com/v2/all?fields=name,capital,region,population,flag,currencies")
EXCHANGE_RATE_API_URL = os.environ.get('EXCHANGE_RATE_API_URL', "https://open.er-api.com/v6/latest/USD")

#Helper function to fetch country data
import requests
from .models import Country

def fetch_countries_from_api(country_name=None):
    """Fetch countries from external API, return data or list of data"""
    try:
        if country_name:
            url = f"https://restcountries.com/v2/name/{country_name}?fields=name,capital,region,population,flag,currencies"
        else:
            url = "https://restcountries.com/v2/all?fields=name,capital,region,population,flag,currencies"

        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        return data

    except requests.RequestException as e:
        print(f"Error fetching countries data: {e}")
        return []

def fetch_exchange_rates():
    #Fetch exchange rates from external API
    try:
        response = requests.get(EXCHANGE_RATE_API_URL, timeout=10)
        response.raise_for_status()
        data = response.json()
        return data.get("rates", {})
    except requests.RequestException as e:
        print(f"Could not fetch data from Exchange Rates API: {str(e)}")
        return {}
    
def extract_currency_code(currencies):
    if not currencies or len(currencies) == 0:
        return None
    if isinstance(currencies, list) and len(currencies) > 0:
        first_currency = currencies[0]
        if isinstance(first_currency, dict):
            return first_currency.get("code")
    return None

def calculate_estimated_gdp(population, exchange_rate):
    """Calculate estimated GDP using the formula: population  random(1000–2000) ÷ exchange_rate"""
    if exchange_rate is None or exchange_rate == 0:
        return None
    
    multiplier = random.randint(1000, 2000)
    gdp = (population * multiplier) / exchange_rate
    return gdp

def generate_summary_image():
    """Generate a summary image containing top countries by GDP and save it."""
    try:
        #Create media directory if it doesn't exist
        os.makedirs('media/summary', exist_ok=True)

        #Get data from the database
        total_countries = Country.objects.count()
        top_countries = Country.objects.filter(estimated_gdp__isnull=False).order_by('-estimated_gdp')[:5]

        status_obj = Status.get_instance()
        last_refresh = status_obj.last_updated_at.strftime('%Y-%m-%d %H:%M:%S UTC') if status_obj.last_updated_at else 'Never'

        #Create image
        img = Image.new('RGB', (800, 600), color='white')
        draw = ImageDraw.Draw(img)

        #Try to use a nice font, fallback to default if not available
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
            text_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
            small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
        except:
            title_font = ImageFont.load_default()
            text_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        #Draw title
        draw.text((20, 20), "Top 5 Countries by Estimated GDP", font=title_font)
        #Draw total countries
        draw.text((50, 100), f"Total Countries: {total_countries}", font=text_font, fill='black')
        # Draw top 5 countries
        draw.text((50, 150), "Top 5 Countries by Estimated GDP:", fill='black', font=text_font)

        y_offset = 200
        for idx, country in enumerate(top_countries, 1):
            gdp_str = f"${country.estimated_gdp:,.2f}" if country.estimated_gdp else "N/A"
            text = f"{idx}. {country.name} - Estimated GDP: {gdp_str}"
            draw.text((70, y_offset), text, fill='black', font=small_font)
            y_offset += 50

            #Draw timestamp
            draw.text((20, 550), f"Last Refreshed At: {last_refresh}", font=small_font, fill='gray')

        #Save image to media/summary/summary.png
        image_path = 'media/summary/summary.png'
        img.save(image_path)

        #Update status with image path (to be worked on later)
        status_obj.summary_image.name = 'summary/summary.png'
        status_obj.save()

        return image_path
    except Exception as e:
        raise Exception(f"Error generating summary image: {str(e)}")
    

#VIewSets
class CountryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Country CRUD operations.
    
    Provides:
    - list: GET /countries/
    - retrieve: GET /countries/{id}/
    - create: POST /countries/
    - update: PUT /countries/{id}/
    - destroy: DELETE /countries/{id}/
    - refresh: POST /countries/refresh/
    - image: GET /countries/image/
    """
    queryset = Country.objects.all()
    serializer_class = CountrySerializer
    lookup_field = 'name'
    lookup_value_regex = '[^/]+' # Allow any character except /
    
    def get_object(self):
        """Custom method to retrieve a country by name"""
        name = self.kwargs.get('name')
        if not name:
            raise ValidationError({"error": "Country name is required"})
            
        # Check if we should force refresh from API
        force_refresh = self.request.query_params.get('refresh', '').lower() in ['true', '1', 'yes']
        
        if force_refresh:
            # Force refresh from the API
            return self.fetch_country_from_api(name)
        
        # Try to find in database first
        queryset = self.filter_queryset(self.get_queryset())
        
        try:
            obj = queryset.get(name__iexact=name)
            self.check_object_permissions(self.request, obj)
            return obj
        except Country.DoesNotExist:
            # If not in database, try to fetch from API
            return self.fetch_country_from_api(name)
    
    def fetch_country_from_api(self, country_name):
        """Fetch country data from the external API"""
        try:
            # Get country data
            country_data_list = fetch_countries_from_api(country_name)
            
            if not country_data_list:
                raise NotFound({"error": "Country not found in external API"})
            
            # Get the first matching country (most relevant match)
            country_data = country_data_list[0] if isinstance(country_data_list, list) else country_data_list
            
            # Extract data
            name = country_data.get('name')
            capital = country_data.get('capital')
            region = country_data.get('region')
            population = country_data.get('population', 0)
            flag_url = country_data.get('flag')
            currencies = country_data.get('currencies', [])
            
            # Get exchange rate
            exchange_rates = fetch_exchange_rates()
            currency_code = extract_currency_code(currencies)
            exchange_rate = None
            if currency_code:
                exchange_rate = exchange_rates.get(currency_code)
            
            # Calculate GDP
            estimated_gdp = 0
            if currency_code and exchange_rate:
                estimated_gdp = calculate_estimated_gdp(population, exchange_rate)
            
            # Check if country exists
            try:
                country = Country.objects.get(name__iexact=name)
                # Update existing country
                country.capital = capital
                country.region = region
                country.population = population
                country.currency_code = currency_code
                country.exchange_rate = exchange_rate
                country.estimated_gdp = estimated_gdp or 0
                country.flag_url = flag_url
                country.save()
            except Country.DoesNotExist:
                # Create new country
                country = Country.objects.create(
                    name=name,
                    capital=capital,
                    region=region,
                    population=population,
                    currency_code=currency_code,
                    exchange_rate=exchange_rate,
                    estimated_gdp=estimated_gdp or 0,
                    flag_url=flag_url
                )
            
            return country
        
        except Exception as e:
            raise NotFound({"error": f"Error fetching country: {str(e)}"})


    def get_queryset(self):
        queryset = Country.objects.all()
        #filter by region
        region = self.request.query_params.get('region')
        if region:
            queryset = queryset.filter(region__iexact=region)
        #filter by currency
        currency = self.request.query_params.get('currency')
        if currency:
            queryset = queryset.filter(currency_code__iexact=currency)
        #sort
        sort = self.request.query_params.get('sort')
        if sort:
            if sort == 'gdp_desc':
                queryset = queryset.order_by('-estimated_gdp')
            elif sort == 'gdp_asc':
                queryset = queryset.order_by('estimated_gdp')
            elif sort == 'population_desc':
                queryset = queryset.order_by('-population')
            elif sort == 'population_asc':
                queryset = queryset.order_by('population')
        return queryset
        
    
    @action(detail=False, methods=['post'])
    def refresh(self, request):
        """Fetch latest country data and update the database."""
        try: 
            countries_data = fetch_countries_from_api()
            exchange_rates = fetch_exchange_rates()
        
            for country_data in countries_data:
                name = country_data.get('name')
                capital = country_data.get('capital')
                region = country_data.get('region')
                population = country_data.get('population', 0)
                flag_url = country_data.get('flag')
                currencies = country_data.get('currencies', [])
            
                if not name or population is None:
                    continue
                #extract currency code
                currency_code = extract_currency_code(currencies)
                #get exchange rate
                exchange_rate = None
                if currency_code:
                    exchange_rate = exchange_rates.get(currency_code)
                #calculate estimated gdp
                estimated_gdp = 0
                if currency_code and exchange_rate:
                    estimated_gdp = calculate_estimated_gdp(population, exchange_rate)

                # Update or create country record
                Country.objects.update_or_create(
                    name=name,
                    defaults={
                        'capital': capital,
                        'region': region,
                        'population': population,
                        'currency_code': currency_code,
                        'exchange_rate': exchange_rate,
                        'estimated_gdp': estimated_gdp or 0,
                        'flag_url': flag_url
                    }
                )
        
            #Update status
            status_obj = Status.get_instance()
            status_obj.total_countries = Country.objects.count()
            status_obj.last_updated_at = datetime.utcnow()
            status_obj.save()

            #Generate image
            try:
                generate_summary_image()
            except Exception as e:
                print(f"Warning: Could not generate summary image: {str(e)}")

            return Response({
                "message": "Countries data refreshed successfully",
                "total_countries": status_obj.total_countries,
                "last_refreshed_at": status_obj.last_updated_at.isoformat()
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "error": "External data source unavailable",
                "details": str(e)
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        
    @action(detail=False, methods=['get'])
    def image(self, request):
        """
        GET /countries/image/
        Serve the generated summary image.
        """
        try: 
            status_obj = Status.get_instance()
            if not status_obj.summary_image:
                return Response({
                    "error": "Summary image not found"
                }, status=status.HTTP_404_NOT_FOUND)
           
            image_path = status_obj.summary_image.path
            if not os.path.exists(image_path):
                return Response({
                    "error": "Summary image file not found"
                }, status=status.HTTP_404_NOT_FOUND)
            return FileResponse(open(image_path, 'rb'), content_type='image/png')
        except Exception as e:
            return Response({
                "error": "Internal server error",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
       
class CountryImageViewSet(viewsets.ViewSet):
    """
    ViewSet for serving the country summary image.
    Provides:
    - GET /countries/image/
    """
    def list(self, request):
        """
        Serve the generated summary image.
        """
        try: 
            status_obj = Status.get_instance()
            if not status_obj.summary_image:
                return Response({
                    "error": "Summary image not found"
                }, status=status.HTTP_404_NOT_FOUND)
           
            image_path = status_obj.summary_image.path
            if not os.path.exists(image_path):
                return Response({
                    "error": "Summary image file not found"
                }, status=status.HTTP_404_NOT_FOUND)
            return FileResponse(open(image_path, 'rb'), content_type='image/png')
        except Exception as e:
            return Response({
                "error": "Internal server error",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class StatusViewSet(viewsets.ViewSet):
    """
    ViewSet for API Status.
    Provides:
    - list: GET /status/
    """
    def list(self, request):
        status_obj = Status.get_instance()
        serializer = StatusSerializer(status_obj)
        return Response(serializer.data)